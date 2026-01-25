def derive_diagnostics(row):
    suspected_system = "Unknown"
    priority = "Normal"

    issues = row.get("Primary_Issues", "")
    rideable = row.get("Rideable_Status", "Yes")
    purchase_year_raw = row.get("Purchase_Year", "2026")

    # FIX YEAR RANGE LIKE "2021-2022"
    try:
        if "-" in purchase_year_raw:
            purchase_year = int(purchase_year_raw.split("-")[0])
        else:
            purchase_year = int(purchase_year_raw)
    except:
        purchase_year = 2026  # fallback safe

    vehicle_age = 2026 - purchase_year

    if "Reduced range" in issues:
        suspected_system = "Battery"
    if "Charging issue" in issues:
        suspected_system = "Charging System"
    if rideable == "No":
        priority = "Critical"

    return {
        "Service_Request_ID": row.get("Service_Request_ID", "NA"),
        "Vehicle_Age_Years": vehicle_age,
        "Suspected_System": suspected_system,
        "Priority_Level": priority
    }
