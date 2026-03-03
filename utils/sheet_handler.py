import gspread
from google.oauth2.service_account import Credentials
import os

SCOPE = [
    "https://spreadsheets.google.com/feeds",
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive.file",
    "https://www.googleapis.com/auth/drive"
]

def setup_sheet(json_keyfile='credentials.json', sheet_name='YC Leads'):
    """
    Connects to Google Sheets using the provided credentials file.
    Returns the Worksheet object.
    """
    if not os.path.exists(json_keyfile):
        raise FileNotFoundError(f"Credentials file '{json_keyfile}' not found.")

    creds = Credentials.from_service_account_file(json_keyfile, scopes=SCOPE)
    client = gspread.authorize(creds)
    
    try:
        sheet = client.open(sheet_name).sheet1 # Access the first sheet
        return sheet
    except gspread.SpreadsheetNotFound:
        raise Exception(f"Spreadsheet '{sheet_name}' not found. Please create it and share with the service account.")

def get_unprocessed_urls(sheet):
    """
    Scans the sheet for rows where 'YC Link' is present but 'Status' is empty.
    Assumes headers are in Row 1.
    Column A: YC Link
    Column B: Status (or any other check)
    
    Returns a list of tuples: (row_index, url)
    """
    # Get all values from the sheet
    all_values = sheet.get_all_values()
    
    # Check headers to ensure format
    if not all_values:
        return []
        
    headers = all_values[0]
    try:
        link_col_idx = headers.index("YC Link")
        status_col_idx = headers.index("Status")
    except ValueError:
        # Fallback if headers aren't exact, or we can just enforce column A and B
        # Let's try to find them loosely or default to 0 and 1
        link_col_idx = 0
        status_col_idx = 1
    
    unprocessed = []
    
    # Iterate skipping header
    for i, row in enumerate(all_values[1:], start=2):
        # Pad row if it's short
        if len(row) <= link_col_idx:
            continue
            
        url = row[link_col_idx].strip()
        
        # Check if URL exists and Status is empty
        status = row[status_col_idx].strip() if len(row) > status_col_idx else ""
        
        if url and not status:
            unprocessed.append((i, url))
            
    return unprocessed

def write_result(sheet, row_index, result):
    """
    Writes the analysis result to the specified row.
    Columns mapping (adjust as needed based on your sheet layout):
    B: Status (Done)
    C: Company Name
    D: Description
    E: Score
    F: Tier
    G: Stage
    H: Founder Outcome
    """
    # Prepare data row (partial update)
    # We use update_cell or update (range)
    # Let's assume a specific schema.
    
    # 1. Update Status
    sheet.update_cell(row_index, 2, "Done") # Col B
    
    if not result:
        sheet.update_cell(row_index, 3, "Error processing")
        return

    company = result.get("company", {})
    score = result.get("score", {})
    
    # Construct the list of values to update
    # starting from Column C (3)
    updates = [
        company.get("name", ""),          # Col C
        company.get("description", ""),   # Col D
        score.get("final_score", 0),      # Col E
        score.get("tier", ""),            # Col F
        score.get("stage_score", ""),     # Col G
        score.get("founder_outcome", 0)   # Col H
    ]
    
    # Update range C{row}:H{row}
    # gspread uses (row, col)
    # Range string approach:
    range_start = f"C{row_index}"
    range_end = f"H{row_index}"
    
    sheet.update(f"{range_start}:{range_end}", [updates])
