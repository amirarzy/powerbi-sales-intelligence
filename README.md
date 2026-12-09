<div align="center">

# SPORTKALA | Sales Intelligence

### Data Engineering · Semantic Modeling · Business Intelligence

**An end-to-end analytics platform transforming fragmented ERP and historical data into unified business intelligence.**

<br>

![Power BI](https://img.shields.io/badge/Power_BI-F2C811?style=for-the-badge&logo=powerbi&logoColor=black)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![SQL Server](https://img.shields.io/badge/SQL_Server-CC2927?style=for-the-badge)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)

![DAX](https://img.shields.io/badge/DAX-Semantic_Analytics-6941C6)
![Power Query](https://img.shields.io/badge/Power_Query-M_Language-217346)
![Git](https://img.shields.io/badge/Git-Version_Control-F05032?logo=git&logoColor=white)
![Version](https://img.shields.io/badge/Version-V1.0_Analytics_MVP-6941C6)
![Status](https://img.shields.io/badge/Status-Release_Preparation-D97706)

<br>

| **14** | **14** | **56** | **10** | **5** |
|:---:|:---:|:---:|:---:|:---:|
| Model Tables | Relationships | DAX Measures | Report Pages | Data Management Modules |

<br>

[Architecture](#system-architecture) ·
[Data Engineering](#data-engineering) ·
[Semantic Model](#semantic-data-model) ·
[Applications](#data-management-applications) ·
[Analytics](#power-bi-analytics) ·
[Roadmap](#development-roadmap)

</div>

---

## Dashboard Preview

![Executive Overview](Documentation/Screenshots/01-executive-overview.jpg)

*All dashboard screenshots use synthetic data.*

[Explore all ten report pages](#dashboard-gallery)

---

## Project Overview

SportKala Sales Intelligence is a real-world analytics engineering project developed for a sports, physiotherapy and medical-supplies distribution business.

Historical transactions were stored in Excel, while newer operational data resided in Sepidar ERP. Inconsistent customer identities, fragmented product classifications and significant currency fluctuations made reliable longitudinal analysis challenging.

The solution integrates these sources into a unified analytical platform, supported by persistent master-data management, human-reviewed entity resolution and a multi-fact semantic model.

**The objective is not simply to visualize data, but to engineer a reliable foundation for business intelligence and future decision support.**

---

## System Architecture

```mermaid
flowchart TD

    subgraph S["01 · Source Systems"]
        EX["Historical Excel<br/>Through Jalali 1402"]
        ERP["Sepidar ERP · SQL Server<br/>From Jalali 1403"]
    end

    subgraph T["02 · Data Engineering"]
        PQ["Power Query / M<br/>Cleaning & Standardization"]
        U["Unified Transaction Data"]
        M["Customer Entity Resolution"]
    end

    subgraph D["03 · Master Data Management"]
        UI["Python / Streamlit<br/>Five Maintenance Modules"]
        CDB[("Customer Resolution DB")]
        PDB[("Product & Exchange Rate DB")]
    end

    subgraph A["04 · Analytical Foundation"]
        SM["Power BI Semantic Model<br/>14 Tables · 14 Relationships"]
        DAX["56 DAX Measures"]
    end

    subgraph R["05 · Business Intelligence"]
        SALES["Executive & Sales"]
        CUSTOMER["Customer Intelligence"]
        PRODUCT["Product Intelligence"]
        INV["Inventory Intelligence"]
    end

    EX --> PQ
    ERP --> PQ
    PQ --> U
    PQ --> M
    M --> CDB
    UI --> CDB
    UI --> PDB
    U --> SM
    CDB --> SM
    PDB --> SM
    SM --> DAX
    DAX --> SALES
    DAX --> CUSTOMER
    DAX --> PRODUCT
    DAX --> INV

    classDef source fill:#E8F0FE,stroke:#5274C5,color:#172554;
    classDef process fill:#F1F5F9,stroke:#64748B,color:#1E293B;
    classDef storage fill:#FFF4DF,stroke:#D69E2E,color:#78350F;
    classDef model fill:#EDE9FE,stroke:#805AD5,color:#312E81;
    classDef output fill:#DCFCE7,stroke:#16A34A,color:#14532D;

    class EX,ERP source;
    class PQ,U,M,UI process;
    class CDB,PDB storage;
    class SM,DAX model;
    class SALES,CUSTOMER,PRODUCT,INV output;
```

The architecture separates source extraction, transformation, business-identity management, analytical calculations and reporting.

Routine ERP access is read-only. Business classifications and matching decisions are maintained independently in local SQLite databases.

---

## Data Engineering

### Multi-Source Integration

| Source | Coverage | Purpose |
|---|---|---|
| Excel | Through Jalali 1402 | Historical sales and returns |
| Sepidar / SQL Server | From Jalali 1403 onward | Operational transactions, master data and stock |
| SQLite | Continuously maintained | Customer identities, product classifications and exchange rates |

Historical and operational transactions are standardized into common analytical structures, enabling continuous reporting across the source-system transition.

### Transformation & Entity Resolution

The data preparation pipeline addresses:

- Persian and Arabic Unicode normalization.
- Customer-name prefixes and inconsistent classifications.
- Duplicate detection and business-rule-based conflict resolution.
- Historical and operational schema alignment.
- Consistent transaction keys, data types and return conventions.
- Persistent customer identity mapping.

Customer resolution combines exact matching, weighted fuzzy candidate generation and human review.

```mermaid
flowchart LR

    A["Source Identities"] --> B["Normalize"]
    B --> C["Exact Match"]
    C --> D{"Resolved?"}
    D -->|Yes| G["Canonical Identity"]
    D -->|No| E["Fuzzy / Manual Review"]
    E --> F["Persistent Decisions"]
    F --> G
    G --> H["DimCustomer"]

    classDef resolved fill:#DCFCE7,stroke:#16A34A,color:#14532D;
    classDef review fill:#FFF4DF,stroke:#D69E2E,color:#78350F;

    class E,F review;
    class G,H resolved;
```

Matching operates at customer-identity grain rather than transaction grain. Approved and rejected decisions are persisted, while unmatched customers retain individual canonical identities.

---

## Semantic Data Model

> **A multi-fact analytical architecture integrating historical transactions, operational ERP records, canonical business identities, hierarchical master data, inventory balances and monthly exchange rates.**

The semantic model is the analytical backbone of the platform.

Instead of relying on a flattened sales table, the architecture preserves multiple transaction grains and connects them through conformed dimensions, controlled relationships and reusable business logic.

### Model Architecture

```mermaid
flowchart TD

    subgraph C["Customer Intelligence"]
        CGR["CustomerGroupRoot"]
        CG["CustomerGroup"]
        DC["DimCustomer"]
        CGR --> CG
        CG --> DC
    end

    subgraph P["Product Intelligence"]
        PCR["ProductCategoryRoot"]
        PC["ProductCategory"]
        PS["ProductS"]
        PCR --> PC
        PC <-->|1:1| PS
    end

    subgraph T["Time & Currency"]
        ER["ExchangeRate"]
        DD["DimDate"]
        ER --> DD
    end

    subgraph F["Transaction Facts"]
        SF["SalesFinal<br/>Invoice Header"]
        SI["SalesItemFinal<br/>Invoice Line"]
        RF["ReturnsFinal<br/>Return Header"]
        RI["ReturnsItemFinal<br/>Return Line"]
        SF --> SI
        RF --> RI
    end

    subgraph I["Inventory"]
        ST["Stock<br/>Current Balances"]
    end

    subgraph X["Analytical Control"]
        IP["Inactivity Days<br/>Disconnected Parameter"]
    end

    DC --> SF
    DC --> RF
    DD --> SF
    DD --> RF
    PS --> SI
    PS --> RI
    PS --> ST

    classDef dimension fill:#E8F0FE,stroke:#5274C5,color:#172554;
    classDef fact fill:#EDE9FE,stroke:#805AD5,color:#312E81;
    classDef control fill:#FFF4DF,stroke:#D69E2E,color:#78350F;
    classDef inventory fill:#DCFCE7,stroke:#16A34A,color:#14532D;

    class CGR,CG,DC,PCR,PC,PS,DD dimension;
    class SF,SI,RF,RI fact;
    class ER,IP control;
    class ST inventory;
```

### Model Composition

| Table | Analytical Role |
|---|---|
| `SalesFinal` | Unified sales invoice headers |
| `SalesItemFinal` | Product-level sales quantities, prices and discounts |
| `ReturnsFinal` | Unified return document headers |
| `ReturnsItemFinal` | Product-level returns and financial adjustments |
| `DimCustomer` | Canonical customer identities across source systems |
| `CustomerGroup` | Detailed customer classifications |
| `CustomerGroupRoot` | Higher-level customer hierarchy |
| `ProductS` | Shared product master dimension |
| `ProductCategory` | Category, brand and profitability classifications |
| `ProductCategoryRoot` | Higher-level product hierarchy |
| `DimDate` | Central Gregorian and Jalali calendar |
| `ExchangeRate` | Monthly IRR-per-USD exchange rates |
| `Stock` | Product inventory by fiscal-year and warehouse references |
| `Inactivity Days` | Disconnected analytical parameter |

### What Makes This Model Different?

| Design Decision | Engineering Value |
|---|---|
| **Multi-grain transaction modeling** | Preserves invoice-header and line-item granularity without unnecessary duplication of transaction attributes. |
| **Independent sales and return facts** | Supports explicit gross-to-net reconciliation and consistent financial and quantity calculations. |
| **Conformed customer and product dimensions** | Enables consistent cross-domain analysis across historical sales, operational transactions, returns and inventory. |
| **Canonical customer architecture** | Decouples analytical customer identity from inconsistent source-system identifiers. |
| **Snowflaked business hierarchies** | Supports multiple levels of customer and product classification without embedding all metadata into transaction facts. |
| **Controlled filter propagation** | Uses deliberate relationship paths, cardinalities and a dedicated one-to-one product classification relationship. |
| **Centralized temporal and currency references** | Supports Jalali time intelligence and monthly FX conversion without replicating exchange rates across transaction rows. |
| **Independent inventory fact** | Separates current stock balances from historical transactional flows. |
| **Disconnected analytical parameters** | Enables interactive customer inactivity analysis through DAX filter context rather than unnecessary physical relationships. |

This architecture combines star-schema principles with snowflaked hierarchies and multiple transaction grains, providing an extensible foundation for advanced analytics.

---

## Data Management Applications

### Python · Streamlit · SQLite

Five dedicated applications provide a business-facing maintenance layer for the analytical model.

| Module | Key Capabilities |
|---|---|
| **01 — Fuzzy Matching** | Weighted name similarity, adjustable confidence threshold, candidate search, approval and rejection, editable canonical names and categories, persistent review decisions. |
| **02 — Manual Matching** | Independent customer search on both sides, canonical-group selection, whole-group merging, explicit final-name and category selection. |
| **03 — Customer Category Editor** | Customer search, incomplete-category filtering, editable classifications, recent-record filters and independent row-level saving. |
| **04 — Product Category Editor** | Reads imported Power BI product records, identifies new or incomplete products, maintains category, brand and profitability attributes, supports sorting and row-level saving. |
| **05 — Exchange Rate Editor** | Jalali-year selection, twelve monthly rate fields, positive-value validation, formatted numeric inputs and persistent FX storage. |

The product editor is designed to access the already-imported `ProductS` model rather than initiate a new ERP extraction.

Product codes and names remain read-only, while business classification attributes are editable.

### Persistent Database Layer

| Database | Tables | Responsibility |
|---|---|---|
| **Customer Resolution** | `customer_join`, `customer_identity`, `canonical_customer`, `match_decision` | Source identities, canonical entities, membership mappings and persistent matching decisions |
| **Product Management** | `product_s`, `product_category`, `product_config`, `exchange_rates` | Product snapshots, editable metadata, configuration and monthly exchange rates |

The separation of source identities from canonical entities allows multiple source records to belong to one analytical customer.

---

## Power BI Analytics

### Ten Integrated Report Pages

| # | Analytical Page | Business Intelligence Delivered |
|:---:|---|---|
| 01 | **Executive Overview** | Centralized revenue, quantity, customer, transaction, pricing, discount and return KPIs |
| 02 | **Sales Analysis** | Monthly and annual sales trends in IRR, USD and quantity |
| 03 | **Sales Growth** | Comparable-period year-over-year financial and volume growth |
| 04 | **Sales Performance** | Average order value, average selling price and units per invoice |
| 05 | **Returns & Discounts** | Monetary and quantity return rates, discount trends and sales-quality indicators |
| 06 | **Customer Performance** | Customer purchasing performance, revenue and segment analysis |
| 07 | **Customer Inactivity** | Adjustable inactivity range, last purchase, historical revenue and actionable customer lists |
| 08 | **Product Performance** | Product rankings and sales performance across brands and categories |
| 09 | **Inventory Overview** | Stock concentration and estimated inventory value by product, brand and category |
| 10 | **Stock Coverage** | Historical sales velocity, estimated coverage and identification of products without positive net sales |

The pages reuse the same semantic model and centralized DAX calculations.

### Dashboard Gallery

<details>
<summary>View nine additional report pages</summary>

**Sales Analysis**

![Sales Analysis](Documentation/Screenshots/02-sales-analysis.png.jpg)

**Sales Growth**

![Sales Growth](Documentation/Screenshots/03-sales-growth.jpg)

**Sales Performance**

![Sales Performance](Documentation/Screenshots/04-sales-performance.jpg)

**Returns & Discounts**

![Returns & Discounts](Documentation/Screenshots/05-returns-discounts.jpg)

**Customer Performance**

![Customer Performance](Documentation/Screenshots/06-customer-performance.jpg)

**Customer Inactivity**

![Customer Inactivity](Documentation/Screenshots/07-customer-inactivity.jpg)

**Product Performance**

![Product Performance](Documentation/Screenshots/08-product-performance.jpg)

**Inventory Overview**

![Inventory Overview](Documentation/Screenshots/09-inventory-overview.jpg)

**Stock Coverage**

![Stock Coverage](Documentation/Screenshots/10-stock-coverage.jpg)

</details>


---

## Analytical Engineering

The DAX layer contains **56 measures** covering financial performance, volume, customer behavior, currency conversion, time intelligence and inventory analysis.

### Financial Logic

Sales and returns are calculated independently before deriving net business performance.

```dax
Net Sales =
    [Gross Sales]
    - [Gross Returns]
    - [Net Discount]
```

```dax
Net Quantity =
    [Sales Quantity]
    - [Return Quantity]
```

### Jalali Calendar & Currency Analytics

The platform preserves Gregorian transaction dates while supporting Jalali reporting periods and comparable-period growth analysis.

USD revenue is calculated at monthly grain before aggregation:

```text
Net Sales USD = Σ (Monthly Net Sales IRR / Monthly FX Rate)
```

This avoids the distortion introduced by converting annual revenue using a single average exchange rate.

The conversion logic handles missing or invalid rates to prevent misleading partial USD totals.

### Inventory Intelligence

Inventory valuation uses an explicitly defined estimated-cost proxy:

```text
Estimated Unit Cost = Last Recorded Sales Price × 0.60

Inventory Value = Current Stock × Estimated Unit Cost
```

USD valuation uses the exchange rate corresponding to the product's last recorded sales month.

Stock coverage is calculated using historical net sales from the corresponding month of Jalali year 1403 onward, with an adjusted start date for recently introduced products.

```text
Average Monthly Sales = Net Quantity / Effective Sales Months

Stock Coverage = Current Stock / Average Monthly Sales
```

Products without positive net sales are prioritized in the coverage table.

> Inventory valuation is an estimate, not accounting cost. Coverage does not yet account for historical stockout periods, and USD conversion is not a complete inflation adjustment.

---

## Technology Stack

| Domain | Technologies & Methods |
|---|---|
| Data Integration | SQL Server, Sepidar ERP, Excel, Power Query, M |
| Data Engineering | Python, SQL, SQLite, schema alignment |
| Master Data Management | Streamlit, canonical identities, persistent mappings |
| Entity Resolution | Exact matching, weighted fuzzy matching, human review |
| Analytics Engineering | Dimensional modeling, DAX, filter context, time intelligence |
| Business Intelligence | Power BI Desktop, interactive analytical reporting |
| Version Control | Git, GitHub, PBIP, text-based report and model definitions |

---

## Project Structure

```text
powerbi-sales-intelligence/
│
├── Design/                  # Themes and visual assets
├── Documentation/           # Technical documentation
├── Mapping/                 # Mapping resources
│
├── PowerBI/
│   ├── SportKala.pbip
│   ├── SportKala.Report/
│   └── SportKala.SemanticModel/
│
├── Python/
│   ├── customer_matching_app.py
│   ├── manual_matching_core.py
│   ├── source_sync.py
│   ├── product_sync.py
│   ├── product_refresh_step.py
│   └── pages/
│       ├── 1_Manual_Matching.py
│       ├── 2_Customer_Category_Editor.py
│       ├── 3_Product_Category_Editor.py
│       └── 4_Exchange_Rate_Editor.py
│
├── SQL/                     # Database resources
├── Source_Data/             # Private source inputs
├── .gitignore
└── README.md
```

This tree represents the local implementation architecture. Operational data stores and confidential source files are excluded from public distribution.

---

## Release Status

### V1.0 — Analytics MVP

| Deliverable | Status |
|---|:---:|
| Data integration and transformation | ✅ Implemented |
| Customer identity resolution | ✅ Implemented |
| Five data-management applications | ✅ Implemented |
| Semantic model and DAX layer | ✅ Implemented |
| Ten analytical report pages | ✅ Implemented |
| Business review of KPI calculations | ✅ Accepted |
| Final report styling and navigation verification | ✅ Styling implemented; navigation verification pending |
| Independent reconciliation and regression testing | 🔶 Partial |
| Sanitized public demo and release package | 🔶 Demo published; release validation pending |

The core analytical implementation is complete locally. The current milestone focuses on final presentation, validation and public release preparation.

### Data Privacy & Reproducibility

This project addresses real operational business requirements. Production customer identities, transaction records, financial figures, database connection details and confidential data stores are excluded from public artifacts.

A public demonstration using synthetic data is available in [Demo](Demo/).

---

## Development Roadmap

| Release | Focus | Key Deliverables | Status |
|---|---|---|:---:|
| **V1.0** | Analytics MVP | Integrated data platform, master-data applications, semantic model and reporting | 🟢 Core implemented |
| **V2.0** | Advanced BI | RFM, cohort analysis, ABC/XYZ, PVM, historical inventory and cost-based profitability | ⚪ Planned |
| **V3.0** | Predictive & Prescriptive Analytics | SKU forecasting, stockout risk, safety stock and reorder recommendations | ⚪ Planned |
| **V4.0** | Enterprise Intelligence | Pipeline automation, monitoring, supplier analytics, security and deployment | ⚪ Planned |

Future releases extend the existing analytical foundation without rebuilding the core architecture.

---

<div align="center">

## Author

### Amir Arzisoltan

**Data Engineering · Analytics Engineering · Business Intelligence**

[![GitHub](https://img.shields.io/badge/GitHub-amirarzy-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/amirarzy)

<br>

**SPORTKALA | Sales Intelligence**

*Engineered for reliable analytics. Designed to evolve into intelligent decision support.*

</div>
