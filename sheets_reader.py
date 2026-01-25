from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/spreadsheets.readonly"]

# YOUR GOOGLE SHEET ID
SPREADSHEET_ID = "1UfO14PnbkOj4aiRpo70rapMAgK9r1FscinFBhC84ME8"

def read_sheet(sheet_name):
    creds = Credentials.from_service_account_file("service_account.json", scopes=SCOPES)
    service = build("sheets", "v4", credentials=creds)

    sheet = service.spreadsheets()
    result = sheet.values().get(
        spreadsheetId=SPREADSHEET_ID,
        range=sheet_name
    ).execute()

    return result.get("values", [])
