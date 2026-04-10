from agent_nodes.agent_state import AgentState
from litellm import completion


def classify_mail(state: AgentState):
    # Use LiteLLM to classify
    response = completion(
        model="gpt-4o-mini", # or gemini-1.5-flash, etc. via LiteLLM
        messages=[{"role": "user", "content": f"Is this an invoice? {state['email_content']}"}]
    )
    # Logic to determine if relevant
    return {"is_relevant": True}

# Define Routing Logic
def route_classification(state: AgentState):
    if state.get("is_relevant") and state.get("has_attachment"):
        return "extract"
    return "end"