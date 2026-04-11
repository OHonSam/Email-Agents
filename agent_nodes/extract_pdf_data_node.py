from agent_nodes.agent_state import AgentState
from agent_nodes.gemini_api_manager import generate_content_with_manager, GeminiModel
import json
import re


def extract_pdf_data(state: AgentState):
    pdf_path = state.get("attachment_path")
    
    if not pdf_path:
        return {"extracted_data": None}

    # Prompt Gemini to extract the table as a structured JSON array
    prompt = """
    Please extract the table data from the attached PDF.
    Return ONLY a valid JSON array of objects representing the rows in the table.
    Do not include markdown blocks like ```json or any other text or any explanation.
    """
    
    try:
        # Use your custom manager which natively handles the PDF file
        # GEMINI_2_5_FLASH or GEMINI_2_5_PRO are excellent for document extraction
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
        
        return {"extracted_data": data}
        
    except Exception as e:
        print(f"Failed to extract PDF data: {e}")
        return {"extracted_data": None}