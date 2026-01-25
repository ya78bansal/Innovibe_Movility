def derive_diagnostics(row):
    """
    Phase-1 Rule Based Diagnostics (Manual Logic)
    """

    # Default values
    suspected_system = "Unknown"
    priority = "Normal"

    # Vehicle Age Logic
    purchase_year = int(row.get("Purchase_Year", 2026))
    vehicle_age = 2026 - purchase_year

    # Issue Logic
    issues = row.get("Primary_Issues", "")

    if "Reduced range" in issues or "Battery heating" in issues:
        suspected_system = "Battery"

    if "Motor noise" in issues:
        suspected_system = "Motor"

    if "Controller issue" in issues:
        suspected_system = "Controller"

    # Priority Logic
    if row.get("Rideable_Status", "Yes") == "No":
        priority = "Critical"

    return {
        "Service_Request_ID": row.get("Service_Request_ID", "UNKNOWN"),
        "Vehicle_Age_Years": vehicle_age,
        "Suspected_System": suspected_system,
        "Priority_Level": priority
    }
