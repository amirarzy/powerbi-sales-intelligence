CREATE TABLE product_s (ProductId TEXT NOT NULL PRIMARY KEY, Title TEXT);
CREATE TABLE product_category (ProductCode TEXT NOT NULL PRIMARY KEY, CategoryLevel2 TEXT, Brand TEXT, ProfitabilityLevel INTEGER CHECK(ProfitabilityLevel IS NULL OR typeof(ProfitabilityLevel)='integer'));
CREATE TABLE product_config (id INTEGER PRIMARY KEY, config TEXT NOT NULL);
CREATE TABLE exchange_rates (
    JalaliYear INTEGER NOT NULL,
    JalaliMonth INTEGER NOT NULL CHECK (JalaliMonth BETWEEN 1 AND 12),
    USD_IRR INTEGER NOT NULL CHECK (USD_IRR > 0),
    UpdatedAt TEXT DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (JalaliYear, JalaliMonth)
);
INSERT INTO product_config (id, config) VALUES (1, '{"product_key": "ProductId", "category_key": "ProductCode", "product_name": "Title", "category_columns": ["ProductCode", "CategoryLevel2", "Brand", "ProfitabilityLevel"]}');
