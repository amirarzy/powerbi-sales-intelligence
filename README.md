<div align="center">

# SPORTKALA · Sales Intelligence

### From Fragmented ERP and Spreadsheet Data to Actionable Business Analytics

**An end-to-end analytics engineering and Power BI project built around a real retail and distribution business.**

![Power BI](https://img.shields.io/badge/Power%20BI-F2C811?style=flat-square&logo=powerbi&logoColor=black)
![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![SQL Server](https://img.shields.io/badge/SQL%20Server-CC2927?style=flat-square)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)
![DAX](https://img.shields.io/badge/DAX-5145CD?style=flat-square)
![Power Query](https://img.shields.io/badge/Power%20Query%20%2F%20M-217346?style=flat-square)

![Milestone](https://img.shields.io/badge/V1.0-Analytics%20MVP-5145CD?style=flat-square)
![Status](https://img.shields.io/badge/Status-Release%20preparation-D97706?style=flat-square)

[Business Challenge](#business-challenge) ·
[Architecture](#architecture) ·
[Analytics](#analytics-suite) ·
[Engineering](#engineering-highlights) ·
[Roadmap](#roadmap)

<br>

| **10** | **14** | **56** | **5** |
| :---: | :---: | :---: | :---: |
| Analytical Pages | Model Tables | DAX Measures | Data Maintenance Workflows |

</div>

---

## Business Challenge

SportKala operates in the sports, physiotherapy and medical-supplies market. Its historical sales records and operational ERP data were distributed across different systems, with inconsistent customer identities, product classifications and reporting conventions.

The challenge was to build a single analytical foundation that could answer practical business questions:

- **Sales:** Is revenue growing in both local currency and USD, or is nominal growth masking weaker performance?
- **Customers:** Which customers generate revenue, and which have stopped purchasing?
- **Products:** Which products, brands and categories drive sales?
- **Inventory:** Where is inventory concentrated, and how long could existing stock support observed sales?

The solution combines data integration, human-reviewed entity resolution, persistent master-data management, dimensional modeling and interactive business intelligence.

---

## Architecture

```mermaid
flowchart TD
    H["Historical Excel<br/>Through Jalali 1402"] --> Q["Power Query / M<br/>Ingestion and standardization"]
    S["Sepidar ERP · SQL Server<br/>From Jalali 1403"] --> Q
    Q --> C["Customer identity resolution<br/>Exact + fuzzy candidates"]
    C --> R["Python / Streamlit<br/>Human review and manual matching"]
    R --> DB[(SQLite<br/>Persistent customer mappings)]
    DB --> D["Canonical customer dimension"]
    Q --> F["Unified sales and returns<br/>Headers + line items"]
    Q --> P["Product master and current stock"]
    P --> E["Python / Streamlit<br/>Product classification editor"]
    E --> MD[(SQLite<br/>Product metadata and FX rates)]
    X["Monthly FX rate editor"] --> MD
    D --> M["Power BI semantic model<br/>14 tables · 14 relationships"]
    F --> M
    P --> M
    MD --> M
    M --> K["DAX<br/>56 analytical measures"]
    K --> V["10 interactive report pages"]
    classDef source fill:#EAF1FF,stroke:#6478B0,color:#172554;
    classDef storage fill:#FFF4DF,stroke:#BD852E,color:#713F12;
    classDef analytics fill:#EDE9FE,stroke:#7C5CCD,color:#312E81;
    class H,S source;
    class DB,MD storage;
    class M,K,V analytics;
```

### Data Integration Strategy

| Layer | Implementation |
|---|---|
| Historical Source | Excel transactions through Jalali year 1402 |
| Operational Source | Sepidar ERP on SQL Server, from Jalali year 1403 onward |
| Transformation | Power Query and M: typing, normalization, joins, append and business rules |
| Master Data | Python, Streamlit and SQLite for persistent identity and classification management |
| Analytical Model | Power BI dimensional model with unified transaction headers and line items |
| Presentation | DAX measures, Jalali calendar filters and interactive reports |

The semantic layer is shared across historical and operational data, rather than maintaining two separate reporting systems.

Routine ERP access is read-only; maintenance decisions are stored locally in SQLite.

---

## Analytics Suite

### V1.0 — Ten Analytical Pages

| # | Report Page | Business Capability |
|:--:|---|---|
| 01 | **Executive Overview** | 15 management KPIs covering revenue, volume, orders, customers, discounts and returns |
| 02 | **Sales Analysis** | Sales trends across Jalali reporting periods |
| 03 | **Sales Growth** | Year-over-year growth in IRR, USD and net quantity |
| 04 | **Sales Performance** | Average order value, selling price and sales productivity trends |
| 05 | **Returns & Discounts** | Monthly monetary and quantity return rates, gross-sales and net discount rates |
| 06 | **Customer Performance** | Customer revenue and purchasing performance |
| 07 | **Customer Inactivity** | Adjustable inactivity range, customer counts, revenue and detailed customer list |
| 08 | **Product Performance** | Product rankings and sales by brand and category |
| 09 | **Inventory Overview** | Top products by stock and estimated value, inventory value by brand and category |
| 10 | **Stock Coverage** | Product-level stock, historical sales velocity, estimated coverage and last sale date |

The analytical content is implemented in the local Power BI project. Final visual design and publication-ready screenshots are part of release preparation.

---

## Engineering Highlights

### 01 · Human-in-the-Loop Customer Identity Resolution

Customer names and identifiers differ between historical Excel records and the operational ERP. Treating every spelling variation as a different customer would distort longitudinal sales and customer metrics.

```mermaid
flowchart LR
    A[Normalize identities] --> B[Exact matching]
    B --> C{Resolved?}
    C -->|Yes| G[Canonical identity]
    C -->|No| D[Fuzzy candidates]
    D --> E[Human review]
    E --> F[Persist decision]
    F --> G
    G --> H[Unified customer dimension]
```

Key implementation features:

- Persian/Arabic character and whitespace normalization with business-specific naming rules.
- Fuzzy candidate generation at customer-identity grain, not transaction grain.
- Reviewable candidates with approved, rejected and unresolved decisions.
- Manual matching across existing canonical groups.
- Editable final customer names and categories.
- Persistent SQLite mappings connecting source identities to canonical analytical IDs, including unmatched singleton customers.

### 02 · Master-Data Maintenance Tools

Five Streamlit workflows support ongoing data maintenance without routine writes to the ERP.

| Workflow | Purpose |
|---|---|
| **Fuzzy Matching** | Review candidate identities and retain matching decisions |
| **Manual Matching** | Resolve identities that automated candidate generation misses |
| **Customer Category Editor** | Maintain canonical customer classifications |
| **Product Category Editor** | Maintain product category, brand and profitability classifications |
| **Exchange Rate Editor** | Maintain monthly IRR-per-USD exchange rates |

The product editor is designed to read the already-imported `ProductS` model and persist category, brand and profitability classifications in SQLite.

Monthly exchange rates are maintained separately from transaction facts.

Independent refresh of merged customer mappings remains a future improvement.

### 03 · Dimensional Modeling

The implemented semantic model uses transaction headers and line items, shared dimensions, category hierarchies and a disconnected inactivity parameter.

```mermaid
flowchart LR
    CGR[CustomerGroupRoot] --> CG[CustomerGroup]
    CG --> DC[DimCustomer]
    DC --> SH[SalesFinal]
    DC --> RH[ReturnsFinal]
    ER[ExchangeRate] --> DD[DimDate]
    DD --> SH
    DD --> RH
    SH --> SL[SalesItemFinal]
    RH --> RL[ReturnsItemFinal]
    PCR[ProductCategoryRoot] --> PC[ProductCategory]
    PC <-->|1:1| PS[ProductS]
    PS --> SL
    PS --> RL
    PS --> ST[Stock]
    ID[Inactivity Days · disconnected]
```

| Model Area | Tables |
|---|---|
| Sales and Returns | `SalesFinal`, `SalesItemFinal`, `ReturnsFinal`, `ReturnsItemFinal` |
| Customer Hierarchy | `DimCustomer`, `CustomerGroup`, `CustomerGroupRoot` |
| Product Hierarchy | `ProductS`, `ProductCategory`, `ProductCategoryRoot` |
| Time and Currency | `DimDate`, `ExchangeRate` |
| Inventory and Parameters | `Stock`, `Inactivity Days` |

### 04 · Jalali Time Intelligence and Currency-Aware Reporting

The model preserves Gregorian transaction dates while exposing Persian-calendar reporting attributes.

Monthly FX conversion uses the rate corresponding to each Jalali reporting month; it does not divide annual sales by a single average annual exchange rate.

```text
Net Sales USD = Σ (Monthly Net Sales IRR / Monthly IRR per USD)
```

Key capabilities:

- Centralized Jalali calendar dimension.
- Monthly exchange-rate management.
- Revenue reporting in both IRR and USD.
- Comparable-period year-over-year analysis.
- Growth analysis across revenue and quantity.
- Currency-aware customer and product analytics.

Missing or invalid rates for months with nonzero net sales suppress the result rather than silently presenting an incomplete USD total.

Monthly YoY measures compare corresponding elapsed days in the prior Jalali year for IRR, USD and quantity.

These calculations are implemented; independent edge-case regression testing remains open.

> USD reporting provides a currency-adjusted perspective, not an inflation-adjusted measure of real purchasing power.

### 05 · Inventory Intelligence

V1.0 uses the latest fiscal-year stock records and an explicitly defined estimated-cost proxy.

| Metric | Business Definition |
|---|---|
| Current Stock | Sum of latest fiscal-year stock quantities |
| Estimated Unit Cost | 60% of the last recorded sales unit price before discount |
| Estimated Inventory Value (IRR) | Stock quantity × estimated unit cost |
| Estimated Inventory Value (USD) | IRR estimate converted using the FX rate of the product's last sale month |
| Average Monthly Sales | Net quantity over the effective analysis period / effective months |
| Stock Coverage | Current stock / average monthly net sales |

The coverage period begins in the corresponding month of Jalali year 1403 and ends at the latest loaded sales date.

For products first sold after that start date, the first recorded sale is used as the effective starting point.

Products with no positive net sales in the period are surfaced first in the stock-coverage table.

**Important distinction:** estimated inventory value is not accounting cost. Products without a valid sales-price or FX reference cannot be valued by this method.

Coverage estimates do not account for historical stockout periods and should not be interpreted as guaranteed demand forecasts or definitive dead-stock classifications.

---

## Selected KPI Definitions

| KPI | Calculation |
|---|---|
| Net Sales | Gross Sales − Gross Returns − Net Discount |
| Net Discount | Sales Discount − Return Discount |
| Net Quantity | Sales Quantity − Return Quantity |
| Invoice Count | Distinct sales invoice keys |
| Active Customers | Distinct nonblank canonical customer IDs with sales |
| Average Order Value (AOV) | Net Sales / Invoice Count |
| Average Selling Price (ASP) | Net Sales / Net Quantity |
| Units per Invoice | Net Quantity / Invoice Count |
| Return Amount Rate | Gross Returns / Gross Sales |
| Return Quantity Rate | Return Quantity / Sales Quantity |
| Sales Discount Rate | Sales Discount / Gross Sales |
| Customer Inactivity | Days since last purchase relative to the latest loaded sales date |

Illustrative DAX from the implemented metric definitions:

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

---

## Technology Stack

| Discipline | Technologies and Methods |
|---|---|
| **Data Integration** | SQL Server, Sepidar ERP, Excel, Power Query, M |
| **Data Engineering** | Python, SQLite, source standardization, persistent mapping |
| **Data Applications** | Streamlit, human-in-the-loop review, master-data editors |
| **Semantic Modeling** | Dimensional modeling, relationships, filter context, header-line grain |
| **Business Intelligence** | Power BI Desktop, DAX, interactive filtering, Jalali time intelligence |
| **Version Control** | Git, GitHub, Power BI Project (`PBIP`), text-based report and model definitions |

---

## Project Organization

The local working project is organized into the following functional areas. This tree describes the project architecture, not a claim that every directory is already available in the public repository.

```text
powerbi-sales-intelligence/
│
├── Design/
│   └── Report design assets and themes
│
├── Documentation/
│   └── Project and technical documentation
│
├── Mapping/
│   └── Mapping-related resources
│
├── PowerBI/
│   ├── SportKala.pbip
│   ├── SportKala.Report/
│   └── SportKala.SemanticModel/
│
├── Python/
│   └── Entity resolution and Streamlit utilities
│
├── Source_Data/
│   └── Private source inputs
│
├── SQL/
│   └── SQL resources and local SQLite data stores
│
├── .gitignore
└── README.md
```

---

## Release Status & Reproducibility

### V1.0 — Analytics MVP

| Workstream | Status |
|---|---|
| Historical and Operational Data Integration | ✅ Implemented locally |
| Customer Resolution and Maintenance Tools | ✅ Implemented locally |
| Semantic Model and DAX Layer | ✅ Implemented locally |
| Ten Analytical Report Pages | ✅ Implemented locally |
| Business Review of KPI Calculations | ✅ Accepted by project owner |
| Independent Source Reconciliation and Regression Testing | 🔶 Not fully completed |
| Final Report Styling and Navigation Verification | 🔶 In progress |
| Sanitized Sample Data and Reproducible Public Package | ⏳ Pending |
| Public Version Tag and Release | ⏳ Pending |

This repository documents the project while its public implementation package is being prepared.

A standalone demo is not yet available. The private implementation requires Power BI Desktop, a configured Python environment, SQLite data stores and access to the authorized source data.

Setup and offline demo instructions will accompany the sanitized package.

### Data Privacy

No production customer records, transaction amounts, private database connection details, operational SQLite files or credentials are included in this README.

Public artifacts must use sanitized or synthetic data; the historical inventory and financial estimates described above are methodological, not disclosed business results.

---

## Roadmap

The project follows an incremental release strategy, delivering increasing analytical depth through four major versions.

```mermaid
flowchart LR
    A["V1.0<br/>Analytics MVP"] --> B["V2.0<br/>Advanced BI"]
    B --> C["V3.0<br/>Predictive Analytics"]
    C --> D["V4.0<br/>Enterprise Intelligence"]
    style A fill:#DCFCE7,stroke:#16A34A,color:#14532D
    style B fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A
    style C fill:#EDE9FE,stroke:#7C3AED,color:#4C1D95
    style D fill:#F1F5F9,stroke:#64748B,color:#334155
```

### V1.0 — Analytics MVP

**Core analytical implementation completed locally**

- Hybrid Excel and ERP data integration.
- Persistent customer identity resolution.
- Interactive master-data management tools.
- Dimensional modeling and DAX calculations.
- Executive, sales, customer and product analytics.
- Currency-aware reporting.
- Estimated inventory valuation.
- Stock coverage analysis.
- Final documentation and release packaging.

### V2.0 — Advanced Business Intelligence

**Planned**

- RFM customer segmentation.
- Customer cohort and retention analysis.
- Customer concentration and churn analytics.
- ABC / XYZ product classification.
- Price–Volume–Mix decomposition.
- Product momentum analysis.
- Historical inventory reconstruction.
- Cost-based profitability analysis.
- Advanced data-quality controls.

### V3.0 — Predictive & Prescriptive Analytics

**Planned**

- SKU-level demand forecasting.
- Time-based model validation and backtesting.
- Forecast accuracy and bias analysis.
- Stockout-risk prediction.
- Safety stock and reorder recommendations.
- Scenario analysis and decision support.

### V4.0 — Enterprise Sales Intelligence

**Planned**

- Automated data pipelines.
- Refresh orchestration and monitoring.
- Row-level security.
- Semantic model performance optimization.
- Supplier and purchasing analytics.
- Operational decision-support workflows.
- Deployment and production readiness.

Future capabilities are planned, not implemented V1.0 features. Forecasting and purchasing recommendations will require appropriate historical data and validation before operational use.

---

## What This Project Demonstrates

- Integration of historical and operational data into a shared analytical model.
- Practical entity resolution with persistent, human-reviewed business decisions.
- Development of supporting data-management applications alongside a BI product.
- Translation of business requirements into explicit KPI definitions and filter logic.
- Currency-aware and Persian-calendar analytics with transparent assumptions.
- A maintainable, version-controlled approach to delivering analytics incrementally.

---

<div align="center">

### Amir Arzisoltan

**Data Analytics · Data Engineering · Business Intelligence**

[![GitHub](https://img.shields.io/badge/GitHub-amirarzy-181717?style=for-the-badge&logo=github)](https://github.com/amirarzy)

*Built around a real business problem. Designed to evolve from reporting to decision support.*

</div>
