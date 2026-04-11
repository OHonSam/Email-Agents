from agent_nodes.agent_state import AgentState
from litellm import completion
from loguru import logger


def classify_mail(state: AgentState):
    # Use LiteLLM to classify
    # response = completion(
    #     model="gemini-2.5-flash", # or gemini-2.5-flash, etc. via LiteLLM
    #     messages=[{"role": "user", "content": f"Is this an invoice? {state['email_content']}"}]
    # )

    subject = state.get("email_subject", "").lower()

    logger.debug(f"Classifying email with subject: {subject}")

    relevant_keywords = ["booking", "bkg", "payment", "due", "amount"]

    if any(keyword in subject for keyword in relevant_keywords):
        return {"is_relevant": True}

    return {"is_relevant": False}

# Define Routing Logic
def route_classification(state: AgentState):
    if state.get("is_relevant") and state.get("has_attachment"):
        return "extract"
    return "end"