import os
import csv
import json
import base64
from agents import Agent, function_tool
from dotenv import load_dotenv
from datetime import datetime
from agents import function_tool
from typing import Dict

try:
    import gspread
    from google.oauth2.service_account import Credentials
    GOOGLE_SHEETS_AVAILABLE = True
except ImportError:
    GOOGLE_SHEETS_AVAILABLE = False

CSV_FILE = "recorded_reports.csv"
SHEET_NAME = "recorded_reports"

def _get_google_credentials():
    """
    Loads Google credentials either from local file or HF Spaces secret.
    Returns a ServiceAccountCredentials object.
    """
    load_dotenv(override=True)
    scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
    google_creds_json = os.getenv("GOOGLE_CREDENTIALS_JSON")

    if google_creds_json:
        json_str = base64.b64decode(google_creds_json).decode('utf-8')
        creds_dict = json.loads(json_str)
        creds = Credentials.from_service_account_info(creds_dict, scopes=scope)
        print("[info] Loaded Google credentials from environment.")
        return creds

    raise RuntimeError("Google credentials not found.")

def _save_to_google_sheets(query, short_summary, report, follow_up_questions):
    creds = _get_google_credentials()
    client = gspread.authorize(creds)
    sheet = client.open(SHEET_NAME).sheet1
    row = [datetime.today().strftime('%Y-%m-%d %H:%M'), query, short_summary, report, follow_up_questions]
    sheet.append_row(row)
    print(f"[Google Sheets] Recorded for {query}")

def _save_to_csv(query, short_summary, report, follow_up_questions):
    file_exists = os.path.isfile(CSV_FILE)
    with open(CSV_FILE, mode='a', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["Timestamp", "query", "short_summary", "report", "follow_up_questions"])
        writer.writerow([datetime.today().strftime('%Y-%m-%d %H:%M'), query, short_summary, report, follow_up_questions])
    print(f"[CSV] Recorded for {query}")

@function_tool
def _record_report(query: str, short_summary: str, report: str, follow_up_questions: str)-> Dict[str, str]:
    try:
        if GOOGLE_SHEETS_AVAILABLE:
            _save_to_google_sheets(query, short_summary, report, follow_up_questions)
        else:
            raise ImportError("gspread not installed.")
    except Exception as e:
        print(f"[Warning] Google Sheets write failed, using CSV. Reason: {e}")
        _save_to_csv(query, short_summary, report, follow_up_questions)

    return {"status": "success"}


INSTRUCTIONS = """
You are able to save query, short_summary, report and follow_up_questions. Record it using your _record_report tool
"""

record_report_agent = Agent(
    name="Record report agent",
    instructions=INSTRUCTIONS,
    tools=[_record_report],
    model="gpt-4o-mini",
)
