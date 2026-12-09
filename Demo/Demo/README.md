# SportKala | Synthetic Analytics Demo

This demonstration contains entirely synthetic records and the final V5 report design. No operational data or ERP connection is needed. The public model retains the original measures and relationships; the import partitions use local synthetic CSVs. Deneb Standalone is included in the report resources.

## Run on Windows

1. Install a recent Power BI Desktop version with PBIP/PBIR support.
2. Close Power BI Desktop and open PowerShell in this Demo folder.
3. Run `powershell -ExecutionPolicy Bypass -File .\Setup_Demo.ps1`.
4. In Power BI select Home > Refresh.

The setup script sets ProjectRoot to its own directory. Do not commit the resulting local path: restore expressions.tmdl before staging changes. If custom visuals are blocked, enable them according to your organization's policy.

## Optional Streamlit demo

From this folder, run `python Python/generate_synthetic_data.py` to initialize synthetic SQLite databases locally, then `python -m pip install -r Python/requirements.txt`, set `$env:CUSTOMER_PROJECT_ROOT = (Get-Location).Path` and run `python -m streamlit run Python/customer_matching_app.py`. Database files are excluded from Git. Streamlit edits do not automatically update CSV-backed report data. The product editor may require the open demo Power BI model.

## Dataset

2,000 report customers, 500 products, 30,000 sales invoices, 150,000 invoice lines, 1,500 returns, 1,500 stock rows and 144 synthetic monthly exchange rates. All data are generated independently with a fixed seed; FX rates are illustrative.

## Validation scope

The report files were merged from the accepted local design and V5 patch; the synthetic model and CSVs remain unchanged. Static checks do not replace a Windows Power BI refresh and visual inspection.
