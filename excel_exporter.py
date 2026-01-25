import pandas as pd
from io import BytesIO

def export_excel_in_memory(raw_data, diagnostics_data):
    raw_df = pd.DataFrame(raw_data)
    diag_df = pd.DataFrame(diagnostics_data)

    output = BytesIO()

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        raw_df.to_excel(writer, sheet_name="RAW_FORM_DATA", index=False)
        diag_df.to_excel(writer, sheet_name="DERIVED_DIAGNOSTICS", index=False)

    output.seek(0)
    return output
