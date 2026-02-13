from sheets_reader import read_sheet

def get_row_by_service_id(sheet_name: str, service_id: str):
    values = read_sheet(sheet_name)
    if not values:
        return None

    headers = values[0]
    rows = values[1:]

    for row in rows:
        row_dict = {headers[i]: row[i] if i < len(row) else "" for i in range(len(headers))}
        if str(row_dict.get("Service_Request_ID", "")).strip() == str(service_id).strip():
            return row_dict

    return None
