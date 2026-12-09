"""Initialize a new, empty product database without private seed records."""
from init_empty_databases import initialize

if __name__ == "__main__":
    initialize("product_management.db", "product_schema.sql")
