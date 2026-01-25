import pandas as pd

def generate_excel(data):
    df = pd.DataFrame(data)

    # Convert cost columns to numeric
    df["Spare Parts Cost"] = pd.to_numeric(df["Spare Parts Cost"])
    df["Labor Cost"] = pd.to_numeric(df["Labor Cost"])

    # Calculate invoice
    df["Total Cost"] = df["Spare Parts Cost"] + df["Labor Cost"]
    df["GST"] = df["Total Cost"] * 0.18
    df["Final Amount"] = df["Total Cost"] + df["GST"]

    # Save files
    df.to_excel("EV_Diagnostic_Report.xlsx", index=False)
