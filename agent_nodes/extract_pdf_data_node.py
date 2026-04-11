from agent_nodes.agent_state import AgentState
from agent_nodes.gemini_api_manager import generate_content_with_manager, GeminiModel
from litellm import completion
import json
import base64
import os


def gemini_pdf_extraction(prompt: str, pdf_path: str):
    try:
        response = generate_content_with_manager(
            prompt=prompt,
            model_enum=GeminiModel.GEMINI_3_FLASH, 
            attached_pdf_file=pdf_path
        )
        
        content = response.text.strip()
        
        # Clean up in case the model wraps the output in markdown code blocks
        if content.startswith("```json"):
            content = content[7:]
        if content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]
            
        data = json.loads(content.strip())
        
        return data
        
    except Exception as e:
        print(f"Failed to extract PDF data: {e}")
        return None
    
def litellm_completion_with_pdf(prompt: str, pdf_path: str):
    try:
        # Read and base64 encode the PDF
        with open(pdf_path, "rb") as f:
            pdf_data = base64.b64encode(f.read()).decode('utf-8')
            
        # Format the attachment as a data URI
        pdf_uri = f"data:application/pdf;base64,{pdf_data}"

        my_api_key = os.getenv("GEMINI_API_KEY_0") or os.getenv("GEMINI_API_KEY")

        response = completion(
            model="gemini/gemini-3.0-flash",
            api_key=my_api_key, # Pass the key explicitly here
            messages=[
                {
                    "role": "user", 
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": pdf_uri}}
                    ]
                }
            ]
        )
        
        # Access the response text using the OpenAI-compatible structure
        content = response.choices[0].message.content.strip()
        
        # Clean up in case the model wraps the output in markdown code blocks
        if content.startswith("```json"):
            content = content[7:]
        if content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]
            
        data = json.loads(content.strip())
        return data
        
    except Exception as e:
        print(f"Failed to extract PDF data with LiteLLM: {e}")
        return None

def extract_pdf_data(state: AgentState, llm_type: str = "litellm"):
    pdf_path = state.get("attachment_path")
    
    if not pdf_path:
        return {"extracted_data": None}

    # Prompt the LLM to extract the table as a structured JSON array
    prompt = """
    Please extract the table data from the attached PDF.
    Return ONLY a valid JSON array of objects representing the rows in the table.
    Duplicate information should be ignored.
    Do not include markdown blocks like ```json or any other text or any explanation.
    """
    
    if llm_type == "gemini":
        data = gemini_pdf_extraction(prompt, pdf_path)
    elif llm_type == "litellm":
        data = litellm_completion_with_pdf(prompt, pdf_path)

    return {"extracted_data": data}