import time
import sys
from utils.sheet_handler import setup_sheet, get_unprocessed_urls, write_result
from core.processor import process_yc_company

def main():
    print("Starting YC Sheet Bot...")
    
    # Connect to Sheet
    try:
        sheet = setup_sheet()
        print("Successfully connected to Google Sheet.")
    except Exception as e:
        print(f"Error connecting to sheet: {e}")
        return

    while True:
        try:
            print("\nChecking for new links...")
            
            # Find unprocessed rows
            unprocessed_rows = get_unprocessed_urls(sheet)
            
            if not unprocessed_rows:
                print("No new links found. Waiting...")
                time.sleep(1) # Short delay if nothing found
            else:
                print(f"Found {len(unprocessed_rows)} new links.")
                
                for row_idx, url in unprocessed_rows:
                    print(f"Processing Row {row_idx}: {url}")
                    
                    # Mark as processing
                    sheet.update_cell(row_idx, 2, "Processing...")
                    
                    try:
                        # Process
                        result = process_yc_company(url)
                        
                        # Write Result
                        write_result(sheet, row_idx, result)
                        print(f"Row {row_idx} updated successfully.")
                        
                    except Exception as e:
                        print(f"Error processing {url}: {e}")
                        sheet.update_cell(row_idx, 2, "Error")
                
                # No sleep here - loop immediately to check again
                continue 
            
        except KeyboardInterrupt:
            print("\nStopping bot...")
            break
        except Exception as e:
            print(f"Unexpected error in main loop: {e}")
            time.sleep(1) # Error backoff

if __name__ == "__main__":
    main()
