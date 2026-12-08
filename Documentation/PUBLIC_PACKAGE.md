# Public source package — V1.0

This package is a sanitized source snapshot, not an offline demo. It contains the semantic model, report definitions, Python applications and empty database schemas. It contains no production databases, imported data caches, raw transactions or customer/product seed files. Keep this checkout separate from the operational project.

## Configuration

Power Query parameters `ProjectRoot`, `SqlServer` and `SqlDatabase` use placeholder values. To use authorized external data, set them locally and set the `CUSTOMER_PROJECT_ROOT` environment variable to the same absolute checkout path **before starting Power BI Desktop**. Supply your own schema-compatible historical workbook at `Source_Data/Historical_Excel/historical_sales.xlsx`. SQL Server authentication is configured locally through Power BI, not in source control. Do not refresh the public report against production sources or commit populated local files.

```powershell
$env:CUSTOMER_PROJECT_ROOT = (Get-Location).Path
python -m pip install -r Python/requirements.txt
python Python/init_empty_databases.py
python -m streamlit run Python/customer_matching_app.py
```

The schema initializer creates empty SQLite databases only. `product_config` stores schema metadata, not business records. Customer synchronization requires a nonempty source dataset. Product editing requires a populated imported `ProductS` model in Power BI Desktop. Product-category hierarchy is deliberately empty; private customer-specific overrides and name-normalization exceptions are removed. General normalization, candidate scoring and matching workflows remain in the source. Real exchange rates are not supplied.

## Validation scope

Source-level checks are not equivalent to Power BI Desktop refresh, application end-to-end testing or independent privacy approval. The supplied report retains ten visible analytical pages and two hidden development pages. Do not distribute any additional operational files or report screenshots without inspection. A synthetic end-to-end dataset and runtime verification remain future work.
