from agent_nodes.agent_state import AgentState
import gspread
import os
import json

def write_to_excel(state: AgentState):
    data = state.get("extracted_data")
    
    # Check if there is data to write
    if not data:
        return state
        
    # Ensure data is a list
    if isinstance(data, dict):
        data = [data]

    try:
        # 1. Authenticate (Handles both GitHub Actions and Local Testing)
        google_creds_env = os.getenv("GOOGLE_SHEET_CREDENTIALS_JSON")
        if google_creds_env:
            # Running on GitHub Actions (loaded from GitHub Secrets)
            creds_auth = json.loads(google_creds_env)
            gc = gspread.service_account_from_dict(creds_auth)
        else:
            # Running locally
            gc = gspread.service_account(filename='sheet_credentials.json')
        
        # 2. Open the spreadsheet using the ID
        sheet_id = os.getenv("GOOGLE_SHEET_ID")
        if not sheet_id:
            raise ValueError("GOOGLE_SHEET_ID is missing from environment variables.")
            
        sheet = gc.open_by_key(sheet_id).sheet1  # Gets the first tab
        
        # 3. Format the data into a list of lists
        headers = list(data[0].keys())
        
        # Build the rows
        rows = []
        for item in data:
            row = [item.get(header, "") for header in headers]
            rows.append(row)
            
        # 4. If the sheet is empty, append the headers first
        if not sheet.get_all_values():
            sheet.append_row(headers)
            
        # 5. Append the parsed rows beneath existing data
        sheet.append_rows(rows)
        print(f"Successfully appended {len(rows)} rows to Google Sheets.")
        
    except Exception as e:
        print(f"Failed to write to Google Sheets: {e}")
    
    return state