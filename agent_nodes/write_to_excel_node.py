from agent_nodes.agent_state import AgentState
import pandas as pd


def write_to_excel(state: AgentState):
    data = state["extracted_data"]
    # Code to append to Excel using openpyxl or pandas
    df = pd.DataFrame([data])
    df.to_csv("database.csv", mode='a', header=False, index=False)
    return state