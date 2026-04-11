from agent_nodes.agent_state import AgentState
import pandas as pd
import os


def write_to_excel(state: AgentState):
    data = state.get("extracted_data")
    
    # Check if there is data to write
    if not data:
        return state
        
    # data is already a list of dictionaries (from JSON array), 
    # so we pass it directly to DataFrame without wrapping it in [ ]
    if isinstance(data, dict):
        df = pd.DataFrame([data]) # Fallback just in case it returns a single object
    else:
        df = pd.DataFrame(data)

    csv_file = "database.csv"
    
    # If the file doesn't exist yet, write the header row. Otherwise, omit it.
    write_header = not os.path.exists(csv_file)
    
    # Write tabular data to CSV
    df.to_csv(csv_file, mode='a', header=write_header, index=False)
    
    return state