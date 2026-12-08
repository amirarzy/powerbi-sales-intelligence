# Python data-management applications

Five Streamlit modules: fuzzy matching, manual matching, customer category editing, product category editing and monthly exchange-rate editing. See [public package notes](../Documentation/PUBLIC_PACKAGE.md) for environment and data requirements.

```powershell
python -m pip install -r Python/requirements.txt
python Python/init_empty_databases.py
python -m streamlit run Python/customer_matching_app.py
```

Run only from a separate public checkout. The empty initialization script refuses to overwrite an existing database. The legacy rebuild/reset utilities are intentionally retained as implementation references; they can reset existing local review decisions and are not initial setup commands. Product sync requires an imported `ProductS` table in one open Power BI Desktop model.
