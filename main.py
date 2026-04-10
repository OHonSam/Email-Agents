from langgraph.graph import StateGraph, END
from agent_nodes.agent_state import AgentState
from litellm import completion
from agent_nodes.fetch_mail_node import fetch_mail
from agent_nodes.classify_mail_node import classify_mail, route_classification
from agent_nodes.extract_pdf_data_node import extract_pdf_data
from agent_nodes.write_to_excel_node import write_to_excel
from loguru import logger


if __name__ == "__main__":
    workflow = StateGraph(AgentState)

    workflow.add_node("fetch", fetch_mail)
    workflow.add_node("classify", classify_mail)
    workflow.add_node("extract", extract_pdf_data)
    workflow.add_node("write", write_to_excel)

    workflow.set_entry_point("fetch")
    workflow.add_conditional_edges("classify", route_classification, {"extract": "extract", "end": END})
    workflow.add_edge("fetch", "classify")
    workflow.add_edge("extract", "write")
    workflow.add_edge("write", END)

    app = workflow.compile()

    initial_state = AgentState(
        email_content="",
        has_attachment=False,
        attachment_path=None,
        is_relevant=False,
        extracted_data=None
    )
    
    logger.info("Starting email processing workflow...")
    
    # Run the compiled graph
    final_state = app.invoke(initial_state)
    
    logger.info("Workflow completed!")
    # Print the final state to see the results
    print(final_state)