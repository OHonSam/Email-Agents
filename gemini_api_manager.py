import time
import os
import logging
import threading
from datetime import datetime, timedelta
from collections import deque
from dataclasses import dataclass
from enum import Enum
from typing import List, Tuple, Optional, Any
from functools import lru_cache
from dotenv import load_dotenv
load_dotenv()

# Third-party imports
import google.api_core.exceptions
from google import genai
from google.genai import types
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log,
)

# Configure Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class GeminiModel(Enum):
    # --- Current Stable Models (Recommended) ---
    GEMINI_2_5_FLASH = "gemini-2.5-flash"          # High throughput, latest stable
    GEMINI_2_5_PRO = "gemini-2.5-pro"              # Reasoning, latest stable
    GEMINI_2_FLASH_LITE = "gemini-2.0-flash-lite"  # Cost-effective, lightweight

    # --- Preview / Frontier Models ---
    GEMINI_3_FLASH = "gemini-3-flash-preview"      # Experimental, fast
    GEMINI_3_PRO = "gemini-3-pro-preview"          # Experimental, reasoning

    # --- Legacy / Deprecated Models ---
    GEMINI_2_FLASH = "gemini-2.0-flash"            # Will be deprecated Mar 2026
    GEMINI_1_5_FLASH = "gemini-1.5-flash"
    GEMINI_1_5_PRO = "gemini-1.5-pro"

@dataclass
class ModelConfig:
    model: GeminiModel
    rpm_limit: int
    rpd_limit: int
    tpm_limit: int

    @classmethod
    def get_config(cls, model: GeminiModel, is_paid: bool = True) -> 'ModelConfig':
        if is_paid:
            configs = {
                # Flash Models (High Throughput)
                GeminiModel.GEMINI_2_5_FLASH:    (2_000, 1_000_000, 4_000_000),
                GeminiModel.GEMINI_2_FLASH:      (2_000, 1_000_000, 4_000_000),
                GeminiModel.GEMINI_2_FLASH_LITE: (4_000, 1_000_000, 4_000_000),
                GeminiModel.GEMINI_1_5_FLASH:    (2_000, 1_000_000, 4_000_000),
                
                # Pro Models (High Intelligence, Lower RPM)
                GeminiModel.GEMINI_2_5_PRO:      (1_000, 1_000_000, 4_000_000),
                GeminiModel.GEMINI_1_5_PRO:      (1_000, 1_000_000, 4_000_000),

                # Preview Models (Often restricted even on Paid)
                # Note: 3.0 Preview limits are volatile. 
                GeminiModel.GEMINI_3_FLASH:      (1_000, 1_000_000, 4_000_000), # Est.
                GeminiModel.GEMINI_3_PRO:        (360,   1_000_000, 2_000_000), # Est.
            }
        else:
            configs = {
                GeminiModel.GEMINI_2_5_FLASH:    (15, 1_500, 1_000_000),
                GeminiModel.GEMINI_2_FLASH:      (15, 1_500, 1_000_000),
                GeminiModel.GEMINI_2_FLASH_LITE: (15, 1_500, 1_000_000),
                GeminiModel.GEMINI_1_5_FLASH:    (15, 1_500, 1_000_000),
                
                GeminiModel.GEMINI_2_5_PRO:      (2, 50, 32_000),
                GeminiModel.GEMINI_1_5_PRO:      (2, 50, 32_000),
                
                GeminiModel.GEMINI_3_FLASH:      (10, 1_500, 1_000_000),
                GeminiModel.GEMINI_3_PRO:        (2, 50, 32_000),
            }
        
        if model in configs:
            rpm, rpd, tpm = configs[model]
            return cls(model, rpm, rpd, tpm)
        raise ValueError(f"Unsupported model: {model}")

class GeminiRateLimiter:
    """
    Thread-safe sliding window rate limiter.
    """
    def __init__(self, config: ModelConfig):
        self.rpm_limit = config.rpm_limit
        self.rpd_limit = config.rpd_limit
        self.tpm_limit = config.tpm_limit
        
        # Deques store timestamps of requests
        self.minute_requests = deque()
        self.daily_requests = deque()
        self.minute_tokens = deque() #(timestamp, token_count)
        
        # Optimization: Track current token sum to avoid O(N) recalculation
        self.current_token_sum = 0
        
        # Lock for thread safety
        self.lock = threading.Lock()

    def _cleanup(self, now: datetime):
        """Remove requests that are outside the time windows."""
        minute_ago = now - timedelta(minutes=1)
        day_ago = now - timedelta(days=1)

        # Cleanup RPM queue
        while self.minute_requests and self.minute_requests[0] <= minute_ago:
            self.minute_requests.popleft()

        # Cleanup TPM queue and update sum
        while self.minute_tokens and self.minute_tokens[0][0] <= minute_ago:
            _, tokens = self.minute_tokens.popleft()
            self.current_token_sum -= tokens

        # Cleanup RPD queue
        while self.daily_requests and self.daily_requests[0] <= day_ago:
            self.daily_requests.popleft()

    def acquire(self, estimated_tokens: int = 0):
        """
        Blocks until the request can be made within rate limits.
        """
        with self.lock:
            while True:
                now = datetime.now()
                self._cleanup(now)
                
                # 1. Check RPM
                if len(self.minute_requests) >= self.rpm_limit:
                    sleep_time = (self.minute_requests[0] + timedelta(minutes=1) - now).total_seconds()
                    logger.warning(f"RPM limit hit. Sleeping {sleep_time:.2f}s")
                    time.sleep(max(0.1, sleep_time))
                    continue # Re-check after sleeping

                # 2. Check TPM
                if (self.current_token_sum + estimated_tokens) > self.tpm_limit:
                    if self.minute_tokens:
                        # Sleep until the oldest token batch expires
                        sleep_time = (self.minute_tokens[0][0] + timedelta(minutes=1) - now).total_seconds()
                        logger.warning(f"TPM limit hit ({self.current_token_sum}/{self.tpm_limit}). Sleeping {sleep_time:.2f}s")
                        time.sleep(max(0.1, sleep_time))
                        continue
                    else:
                        # Edge case: Single request is larger than limit (shouldn't happen with reasonable limits)
                        logger.error("Request exceeds total TPM limit.")
                        break

                # 3. Check RPD
                if len(self.daily_requests) >= self.rpd_limit:
                    sleep_time = (self.daily_requests[0] + timedelta(days=1) - now).total_seconds()
                    logger.warning(f"RPD limit hit. Sleeping {sleep_time:.2f}s")
                    time.sleep(max(1.0, sleep_time))
                    continue

                # If we get here, we are safe to proceed. Record the request.
                self.minute_requests.append(now)
                self.daily_requests.append(now)
                self.minute_tokens.append((now, estimated_tokens))
                self.current_token_sum += estimated_tokens
                break

class ApiKeyManager:
    """
    Manages a pool of API keys and assigns them to requests using a load-balancing strategy.
    """
    def __init__(self):
        self.clients: List[genai.Client] = []
        self.rate_limiters: List[GeminiRateLimiter] = []
        self.worker_counts: List[int] = [] # Active requests per client
        self.lock = threading.RLock()

    def add_client(self, client: genai.Client, config: ModelConfig):
        with self.lock:
            self.clients.append(client)
            self.rate_limiters.append(GeminiRateLimiter(config))
            self.worker_counts.append(0)

    def get_client(self) -> Tuple[Optional[genai.Client], Optional[GeminiRateLimiter], int]:
        """
        Returns the least busy client and its rate limiter.
        """
        with self.lock:
            if not self.clients:
                return None, None, -1

            # Find client with minimum active workers
            min_workers = min(self.worker_counts)
            idx = self.worker_counts.index(min_workers)
            
            self.worker_counts[idx] += 1
            return self.clients[idx], self.rate_limiters[idx], idx

    def release_client(self, idx: int):
        """Decrements the worker count for the client."""
        with self.lock:
            if 0 <= idx < len(self.worker_counts):
                self.worker_counts[idx] = max(0, self.worker_counts[idx] - 1)

# Global Manager Instance
_MANAGER = None

@lru_cache(maxsize=None)
def get_manager(model_enum: GeminiModel) -> ApiKeyManager:
    """Singleton-like accessor for the manager, initializing it if needed."""
    global _MANAGER
    if _MANAGER:
        return _MANAGER

    manager = ApiKeyManager()
    config = ModelConfig.get_config(model_enum)
    
    # Initialize keys from environment
    # Looks for GEMINI_API_KEY_0, GEMINI_API_KEY_1, etc.
    idx = 0
    while True:
        key_name = f"GEMINI_API_KEY_{idx}"
        api_key = os.getenv(key_name)
        
        if not api_key:
            # Fallback: check simple GEMINI_API_KEY if no indexed keys exist and it's the first try
            if idx == 0 and os.getenv("GEMINI_API_KEY"):
                api_key = os.getenv("GEMINI_API_KEY")
            else:
                break
        
        try:
            client = genai.Client(api_key=api_key)
            manager.add_client(client, config)
            logger.info(f"Loaded {key_name}")
        except Exception as e:
            logger.error(f"Failed to load {key_name}: {e}")
            
        idx += 1
    
    if not manager.clients:
        raise ValueError("No API keys found in environment variables.")
        
    _MANAGER = manager
    return _MANAGER


# --- Usage Wrapper ---
@retry(
    retry=retry_if_exception_type((
        google.api_core.exceptions.ResourceExhausted,
        google.api_core.exceptions.ServiceUnavailable,
        google.api_core.exceptions.TooManyRequests
    )),
    wait=wait_exponential(multiplier=1, min=2, max=30),
    stop=stop_after_attempt(5),
    before_sleep=before_sleep_log(logger, logging.WARNING)
)
def generate_content_with_manager(
    prompt: str, 
    model_enum: GeminiModel = GeminiModel.GEMINI_2_FLASH,
    attached_pdf_file: Optional[str | bytes] = None
):
    """
    Generates content with rate limiting, load balancing, and PDF support.
    
    Args:
        prompt: The text prompt.
        model_enum: The model to use.
        attached_pdf_file: Path to a PDF file (str) OR raw bytes of the PDF.
    """
    manager = get_manager(model_enum)
    client, limiter, idx = manager.get_client()
    
    if not client:
        raise RuntimeError("No clients available")

    try:
        # 1. Prepare Content Parts
        content_parts = []
        
        # Handle PDF attachment
        if attached_pdf_file:
            pdf_data = None
            
            # Case A: File Path
            if isinstance(attached_pdf_file, str):
                try:
                    with open(attached_pdf_file, "rb") as f:
                        pdf_data = f.read()
                except IOError as e:
                    logger.error(f"Failed to read PDF file: {e}")
                    raise
            # Case B: Raw Bytes
            elif isinstance(attached_pdf_file, bytes):
                pdf_data = attached_pdf_file
                
            if pdf_data:
                # In the new google-genai SDK, you use types.Part directly
                content_parts.append(
                    types.Part.from_bytes(
                        data=pdf_data,
                        mime_type="application/pdf"
                    )
                )

        # Add the text prompt
        content_parts.append(types.Part.from_text(text=prompt))

        # 2. Estimate Tokens (Rough calculation)
        # PDF token estimation is tricky; we add a buffer (e.g., 2000 tokens per page avg)
        # or a fixed buffer if we can't count pages easily.
        estimated_tokens = len(prompt) // 3 
        if attached_pdf_file:
            estimated_tokens += 5000  # Conservative buffer for the PDF
            
        # 3. Wait for Rate Limits
        limiter.acquire(estimated_tokens)
        
        # 4. Call API
        response = client.models.generate_content(
            model=model_enum.value,
            contents=[
                types.Content(
                    role="user",
                    parts=content_parts
                )
            ]
        )
        return response
        
    finally:
        manager.release_client(idx)

# Example Usage
if __name__ == "__main__":
    # Ensure env vars are set before running
    # os.environ["GEMINI_API_KEY_0"] = "..."
    
    try:
        response = generate_content_with_manager("Explain quantum computing briefly.", model_enum=GeminiModel.GEMINI_2_5_FLASH)
        print(response.text)
    except Exception as e:
        logger.error(f"Operation failed: {e}")