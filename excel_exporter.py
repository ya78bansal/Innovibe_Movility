import pandas as pd

def export_excel(raw_data, diagnostics_data):
    """
    Phase-1 Excel Export for Industry Deliverable
    Creates RAW and DERIVED Excel files
    """

    # Convert to DataFrame
    raw_df = pd.DataFrame(raw_data)
    diag_df = pd.DataFrame(diagnostics_data)

    # Save Raw Data Export
    raw_df.to_excel("RAW_FORM_DATA_EXPORT.xlsx", index=False)

    # Save Derived Diagnostics Export
    diag_df.to_excel("DERIVED_DIAGNOSTICS_EXPORT.xlsx", index=False)

    return "Excel files generated successfully"
