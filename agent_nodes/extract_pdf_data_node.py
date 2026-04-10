from agent_nodes.agent_state import AgentState
from litellm import completion
import json


def extract_pdf_data(state: AgentState):
    # Code to read PDF (e.g., using PyMuPDF)
    pdf_text = "Total amount: $500, Date: 2026-04-10" 
    
    # Use LiteLLM with JSON mode to extract structured data
    response = completion(
        model="gpt-4o",
        messages=[{"role": "user", "content": f"Extract JSON with amount and date: {pdf_text}"}],
        response_format={ "type": "json_object" }
    )
    data = json.loads(response.choices[0].message.content)
    return {"extracted_data": data}
