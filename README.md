<div align="center">

# SPORTKALA | Sales Intelligence

### End-to-End Data Engineering, Master Data Management & Business Intelligence

**Turning fragmented historical and ERP data into a unified, currency-aware analytical platform for business decision-making.**

<br>

![Power BI](https://img.shields.io/badge/Power%20BI-F2C811?style=for-the-badge&logo=powerbi&logoColor=black)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![SQL Server](https://img.shields.io/badge/SQL%20Server-CC2927?style=for-the-badge)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)

![DAX](https://img.shields.io/badge/DAX-Semantic%20Analytics-6941C6?style=flat-square)
![Power Query](https://img.shields.io/badge/Power%20Query-M%20Language-217346?style=flat-square)
![Git](https://img.shields.io/badge/Git-Version%20Control-F05032?style=flat-square&logo=git&logoColor=white)
![PBIP](https://img.shields.io/badge/Power%20BI-PBIP%20Architecture-E6B800?style=flat-square)

![Version](https://img.shields.io/badge/Milestone-V1.0%20Analytics%20MVP-6941C6)
![Status](https://img.shields.io/badge/Status-Release%20Preparation-D97706)

<br>

| **14** | **14** | **56** | **10** | **5** |
|:---:|:---:|:---:|:---:|:---:|
| Model Tables | Relationships | DAX Measures | Report Pages | Data Management Modules |

<br>

[Overview](#project-overview) ·
[Architecture](#system-architecture) ·
[Data Model](#semantic-data-model) ·
[Entity Resolution](#customer-entity-resolution) ·
[Applications](#data-management-applications) ·
[Analytics](#power-bi-analytics-suite) ·
[Roadmap](#development-roadmap)

</div>

---

## Project Overview

SportKala Sales Intelligence is an end-to-end analytics platform developed around the operational requirements of a real sports, physiotherapy and medical-supplies distribution business.

The project extends beyond conventional dashboard development. It combines:

- Multi-source data integration and transformation.
- Persian-language data cleaning and standardization.
- Human-in-the-loop customer entity resolution.
- Persistent master-data management using Python and SQLite.
- Multi-fact dimensional modeling.
- Advanced DAX calculations and Jalali time intelligence.
- Currency-aware financial analytics.
- Customer, product and inventory intelligence.

The objective is to transform disconnected operational records into a consistent analytical foundation that supports both day-to-day reporting and future predictive decision-making.

> **Built as an analytics system, not simply a collection of Power BI dashboards.**

---

## Business Challenges

| Business Challenge | Implemented Solution |
|---|---|
| Historical and operational data distributed across separate systems | Unified Excel and ERP data integration |
| Inconsistent customer names and duplicate identities | Exact, fuzzy and manual entity resolution |
| Customer classifications requiring continuous maintenance | Persistent canonical customer management |
| Inconsistent product metadata | Interactive product master-data editor |
| Currency depreciation distorting nominal revenue growth | Monthly USD conversion and comparable-period analytics |
| Limited visibility into inactive customers | Adjustable inactivity analysis |
| Capital concentrated in inventory | Estimated inventory valuation and stock coverage |
| Fragmented management reporting | Ten integrated analytical report pages |

---

## System Architecture

The platform separates source ingestion, transformation, master-data maintenance, semantic modeling and analytical presentation.

```mermaid
flowchart TD

    subgraph Sources["01 · Source Systems"]
        EX["Historical Excel<br/>Transactions through 1402"]
        ERP["Sepidar ERP<br/>SQL Server · 1403 onward"]
    end

    subgraph Processing["02 · Data Integration"]
        PQ["Power Query / M"]
        CLEAN["Cleaning, normalization<br/>and standardization"]
        UNION["Historical and operational<br/>data integration"]
    end

    subgraph Management["03 · Master Data Management"]
        MATCH["Customer identity resolution"]
        REVIEW["Python / Streamlit<br/>Human review"]
        CDB[("Customer resolution<br/>SQLite database")]
        PRODUCT["Product classification editor"]
        FX["Exchange rate editor"]
        PDB[("Product management<br/>SQLite database")]
    end

    subgraph Modeling["04 · Analytical Foundation"]
        MODEL["Power BI Semantic Model<br/>14 tables · 14 relationships"]
        DAX["DAX Analytical Layer<br/>56 measures"]
    end

    subgraph Reporting["05 · Business Intelligence"]
        EXEC["Executive and Sales"]
        CUSTOMER["Customer Intelligence"]
        PROD["Product Intelligence"]
        INV["Inventory Intelligence"]
    end

    EX --> PQ
    ERP --> PQ
    PQ --> CLEAN
    CLEAN --> UNION
    CLEAN --> MATCH
    MATCH --> REVIEW
    REVIEW --> CDB
    UNION --> MODEL
    CDB --> MODEL
    PRODUCT --> PDB
    FX --> PDB
    PDB --> MODEL
    MODEL --> DAX
    DAX --> EXEC
    DAX --> CUSTOMER
    DAX --> PROD
    DAX --> INV

    classDef source fill:#E8F0FE,stroke:#5274C5,color:#172554;
    classDef process fill:#F1F5F9,stroke:#64748B,color:#1E293B;
    classDef database fill:#FFF4DF,stroke:#D69E2E,color:#78350F;
    classDef analytics fill:#EDE9FE,stroke:#805AD5,color:#312E81;
    classDef output fill:#DCFCE7,stroke:#16A34A,color:#14532D;

    class EX,ERP source;
    class PQ,CLEAN,UNION,MATCH,REVIEW,PRODUCT,FX process;
    class CDB,PDB database;
    class MODEL,DAX analytics;
    class EXEC,CUSTOMER,PROD,INV output;
```

### Architectural Principles

| Layer | Responsibility |
|---|---|
| Source | Historical records and operational ERP data |
| Transformation | Reproducible Power Query and Python processing |
| Master Data | Persistent identity mappings and business classifications |
| Semantic Model | Shared analytical dimensions, facts and relationships |
| Calculation | Centralized, reusable DAX measures |
| Presentation | Interactive business intelligence and management reporting |

Routine ERP access is read-only. Master-data maintenance decisions are persisted locally rather than directly modifying the operational database.

---

## Data Integration & Transformation

### Hybrid Source Strategy

The project integrates two generations of business data:

| Source | Coverage | Technology |
|---|---|---|
| Historical transactions | Through Jalali year 1402 | Excel |
| Operational transactions | From Jalali year 1403 onward | Sepidar ERP / SQL Server |
| Customer identity mappings | Maintained continuously | SQLite |
| Product classifications | Maintained continuously | SQLite |
| Exchange rates | Monthly historical rates | SQLite |

Historical and operational records feed the same analytical model rather than remaining isolated reporting branches.

### Transformation Pipeline

```mermaid
flowchart LR

    A["Source ingestion"] --> B["Data typing"]
    B --> C["Text normalization"]
    C --> D["Business rules"]
    D --> E["Entity mapping"]
    E --> F["Schema alignment"]
    F --> G["Append and merge"]
    G --> H["Analytical tables"]
```

Implemented transformations include:

- Persian and Arabic character normalization.
- Whitespace and customer-prefix handling.
- Business-specific customer category standardization.
- Duplicate detection and conflict resolution.
- Gregorian and Jalali date integration.
- Historical and operational invoice schema alignment.
- Consistent sales and return quantity conventions.
- Canonical customer and product key integration.

Transformation logic is separated from analytical calculations to improve maintainability and reduce duplicated business rules.

---

## Semantic Data Model

> **A unified analytical architecture spanning multiple source systems, transaction types, business entities, reporting periods and currencies.**

The semantic model is the analytical backbone of the platform.

Rather than relying on a flattened transaction table or direct reporting against raw ERP objects, the project uses a structured, multi-fact dimensional architecture with shared dimensions, normalized business hierarchies, transaction header–line separation and dedicated analytical control tables.

<div align="center">

| **14** | **14** | **56** | **2** |
|:---:|:---:|:---:|:---:|
| Analytical Tables | Model Relationships | DAX Measures | Integrated Transaction Systems |

</div>

### Semantic Model Architecture

```mermaid
flowchart TD

    subgraph Customer["Customer Dimension & Hierarchy"]
        CGR["CustomerGroupRoot"]
        CG["CustomerGroup"]
        DC["DimCustomer"]
        CGR --> CG
        CG --> DC
    end

    subgraph Product["Product Dimension & Hierarchy"]
        PCR["ProductCategoryRoot"]
        PC["ProductCategory"]
        PS["ProductS"]
        PCR --> PC
        PC <-->|1:1| PS
    end

    subgraph Calendar["Calendar & Currency"]
        ER["ExchangeRate"]
        DD["DimDate"]
        ER --> DD
    end

    subgraph Transactions["Transaction Facts"]
        SF["SalesFinal<br/>Invoice Header"]
        SI["SalesItemFinal<br/>Invoice Line"]
        RF["ReturnsFinal<br/>Return Header"]
        RI["ReturnsItemFinal<br/>Return Line"]
        SF --> SI
        RF --> RI
    end

    subgraph Inventory["Inventory Fact"]
        ST["Stock<br/>Current Inventory"]
    end

    subgraph Parameters["Analytical Parameters"]
        IP["Inactivity Days<br/>Disconnected"]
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

### Model Components

| Table | Model Role | Grain / Analytical Responsibility |
|---|---|---|
| `SalesFinal` | Sales header fact | One row per unified sales invoice |
| `SalesItemFinal` | Sales line fact | Individual invoice lines, product quantities, prices and discounts |
| `ReturnsFinal` | Return header fact | One row per unified return document |
| `ReturnsItemFinal` | Return line fact | Individual returned product lines and financial adjustments |
| `DimCustomer` | Conformed dimension | One canonical analytical customer identity |
| `CustomerGroup` | Customer hierarchy | Detailed customer classifications |
| `CustomerGroupRoot` | Customer hierarchy | Higher-level customer segments |
| `ProductS` | Product dimension | One product master identity per product code |
| `ProductCategory` | Product classification | Category, brand and profitability attributes |
| `ProductCategoryRoot` | Product hierarchy | Higher-level product categories |
| `DimDate` | Calendar dimension | Daily Gregorian and Jalali reporting attributes |
| `ExchangeRate` | Currency reference | One exchange rate per Jalali month |
| `Stock` | Inventory fact | Product stock records by fiscal-year and warehouse references |
| `Inactivity Days` | Disconnected parameter | User-controlled customer inactivity range |

### Key Engineering Decisions

#### 1. Transaction Header–Line Separation

Sales and return documents retain their respective header and line-level structures.

This preserves transaction grain and avoids unnecessary duplication of invoice-level attributes across product lines.

```text
SalesFinal
    └── SalesItemFinal

ReturnsFinal
    └── ReturnsItemFinal
```

The architecture supports both invoice-level and product-level analysis while keeping sales and returns independently measurable.

#### 2. Conformed Customer and Product Dimensions

The same customer and product identities are shared across sales and return facts.

Product identities are additionally connected to inventory records.

This enables consistent cross-domain analysis without independently maintaining customer or product definitions in each fact table.

#### 3. Persistent Canonical Customer Identity

Operational customer identifiers and historical customer identifiers are resolved into a common analytical identity.

```text
Historical Customer Key
          \
           → Canonical Customer ID
          /
Sepidar Customer Key
```

This allows longitudinal customer analysis despite source-specific identifiers, naming differences and approved identity merges.

#### 4. Controlled Relationship Architecture

The model uses:

- One-to-many fact–dimension relationships.
- Shared customer and calendar dimensions.
- Product-to-transaction and product-to-inventory relationships.
- Hierarchical customer and product classifications.
- An explicit one-to-one product classification relationship.
- A disconnected parameter table for interactive inactivity analysis.

Filter propagation is deliberately structured around analytical responsibilities rather than connecting tables indiscriminately.

#### 5. Currency as a Separate Analytical Reference

Monthly exchange rates are maintained outside transaction facts.

```text
ExchangeRate
      |
      v
   DimDate
      |
      +----> SalesFinal
      |
      +----> ReturnsFinal
```

This prevents unnecessary replication of exchange rates across transaction rows and centralizes currency maintenance.

#### 6. Inventory as an Independent Fact

Current inventory is modeled separately from sales and returns, preserving its fiscal-year and warehouse grain.

Current-stock analysis is intentionally distinguished from historical sales-period analysis.

Historical inventory movements and daily stock reconstruction are planned extensions.

### Why This Architecture Matters

| Engineering Feature | Business Value |
|---|---|
| Multi-fact dimensional modeling | Consistent cross-domain analytics |
| Header–line separation | Preserved transaction grain |
| Canonical customer identities | Reliable longitudinal customer reporting |
| Shared business hierarchies | Consistent product and customer segmentation |
| Central calendar | Unified Jalali time intelligence |
| Separate currency reference | Maintainable FX calculations |
| Disconnected analytical parameters | Flexible interactive analysis |
| Independent inventory fact | Clear separation of stock balances and sales flows |

The model provides an extensible analytical foundation for future retention analysis, forecasting, inventory optimization and purchasing recommendations.

---

## Customer Entity Resolution

Customer identity resolution is a core engineering component of the project.

Historical Excel and ERP records may represent the same business customer using different spellings, identifiers, prefixes or classifications.

Without resolving these differences, customer counts, lifetime revenue, purchasing frequency and inactivity analysis become unreliable.

### Resolution Pipeline

```mermaid
flowchart TD

    A["Historical Customer Records"] --> C["Normalization"]
    B["Sepidar Customer Records"] --> C

    C --> D["Exact Matching"]
    D --> E{"Resolved?"}

    E -->|Yes| J["Canonical Customer"]
    E -->|No| F["Weighted Fuzzy Matching"]

    F --> G["Candidate Review"]
    G --> H{"User Decision"}

    H -->|Approved| I["Merge Identity Groups"]
    H -->|Rejected| K["Persist Rejection"]
    H -->|Unresolved| L["Retain Review Candidate"]

    I --> J
    K --> M["Preserve Separate Identities"]
    L --> M

    J --> N[("Persistent SQLite Mapping")]
    M --> N

    N --> O["DimCustomer"]

    classDef resolved fill:#DCFCE7,stroke:#16A34A,color:#14532D;
    classDef review fill:#FFF4DF,stroke:#D69E2E,color:#78350F;
    classDef storage fill:#EDE9FE,stroke:#805AD5,color:#312E81;

    class J,I resolved;
    class F,G,H review;
    class N,O storage;
```

### Matching Strategy

- Exact matching is performed before fuzzy matching.
- Similarity scoring operates at customer-identity grain rather than transaction grain.
- Distinguishing name tokens receive greater importance than generic business descriptors.
- Generic customer names are excluded from inappropriate fuzzy proposals.
- Ambiguous identity decisions require human review.
- Approved and rejected decisions are persisted.
- Manual matching supports cases missed by automated candidate generation.
- Unmatched customers retain valid individual canonical identities.

### Canonical Identity Management

A canonical customer can contain multiple historical and operational source identities.

When two canonical groups are merged, the entire membership of both groups is resolved into the selected final identity.

Final customer names and categories are governed by explicit business rules, with manual override available when automatic resolution is inappropriate.

This approach separates business identity from source-system identifiers.

---

## Data Management Applications

### Python · Streamlit · SQLite

The platform includes five dedicated data-maintenance modules.

These applications form an operational master-data management layer supporting the analytical model.

They are not standalone dashboard demonstrations: each module addresses a specific data-quality or data-maintenance requirement.

```mermaid
flowchart LR

    A["Fuzzy Matching"]
    B["Manual Matching"]
    C["Customer Category Editor"]
    D["Product Category Editor"]
    E["Exchange Rate Editor"]

    A --> F[("Customer Resolution DB")]
    B --> F
    C --> F

    D --> G[("Product Management DB")]
    E --> G

    F --> H["Power BI"]
    G --> H

    classDef app fill:#E8F0FE,stroke:#5274C5,color:#172554;
    classDef database fill:#FFF4DF,stroke:#D69E2E,color:#78350F;

    class A,B,C,D,E app;
    class F,G database;
```

### 01 · Fuzzy Matching

**Human-reviewed customer identity resolution**

Automated candidate generation identifies potentially equivalent customers across historical and operational sources.

The review application provides:

- Weighted customer-name similarity.
- Adjustable matching threshold.
- Candidate confidence scores.
- Independent customer search.
- Approved, Rejected and Unresolved decisions.
- Editable canonical customer names.
- Editable final customer classifications.
- Pagination and review-status indicators.
- Persistent matching decisions in SQLite.

Candidate generation and user approval are separated to avoid unnecessary recalculation during routine review.

**Business value:** reduces fragmented customer identities while retaining human control over ambiguous matches.

---

### 02 · Manual Matching

**Explicit resolution of customer identities missed by automated matching**

The manual matching module allows the user to select customer records or existing canonical groups independently.

Features include:

- Independent search on both sides.
- Selection of customer identities and canonical groups.
- Manual selection of the final customer name.
- Manual selection of the final category.
- Whole-group identity merging.
- Persistent updates to canonical membership.

Manual matching complements fuzzy candidate generation rather than replacing it.

**Business value:** enables correction of complex identity conflicts that cannot reliably be resolved through name similarity alone.

---

### 03 · Customer Category Editor

**Continuous maintenance of customer classifications**

Customer categories may evolve independently of the original source records.

This module supports:

- Customer search.
- Canonical customer category editing.
- Filtering customers with incomplete classifications.
- Selection from existing business categories.
- Entry of new category values.
- Independent row-level saving.
- Manual classification overrides.
- Recent-record filters for maintenance workflows.

Changes are stored in the canonical customer database rather than directly modifying historical Excel or operational ERP classifications.

**Business value:** maintains consistent customer segmentation across historical and current transactions.

---

### 04 · Product Category Editor

**Interactive product master-data management**

The product editor is designed to retrieve product master records from the existing imported Power BI model.

This avoids requiring a direct ERP connection each time product classifications are maintained.

Features include:

- Automatic reading of the imported `ProductS` model on page entry.
- Product code and product name search.
- Identification of new and incompletely classified products.
- Editable product categories.
- Editable brand classifications.
- Editable profitability levels.
- Product-code sorting.
- Pagination and independent row-level saving.
- Preservation of existing product metadata.

Product codes and names are treated as read-only source attributes.

The profitability classification retains numeric storage codes:

| Code | Classification |
|:---:|---|
| 0 | Variable |
| 1 | Low |
| 2 | High |

These classifications are business attributes, not calculated accounting profit margins.

```mermaid
flowchart LR

    A["Imported Power BI<br/>ProductS"] --> B["Read-only Model Access"]
    B --> C["SQLite Product Snapshot"]
    C --> D["Streamlit Product Editor"]
    D --> E[("Product Classification")]
    E --> F["Independent ProductCategory<br/>Power BI Import"]
```

**Business value:** enables continuous product metadata maintenance without unnecessarily refreshing operational source data.

---

### 05 · Exchange Rate Editor

**Centralized monthly exchange-rate management**

The exchange rate application maintains monthly historical IRR-per-USD exchange rates.

Features include:

- Jalali year selection.
- Twelve monthly rate fields.
- Editable currency-rate values.
- Positive-rate validation.
- Thousands-separated number formatting.
- Persistent SQLite storage.
- Independent maintenance of exchange rates outside transaction facts.

The documented initial dataset contains 129 monthly exchange rates covering Jalali 1395/01 through 1405/09.

**Business value:** supports consistent financial comparison across periods with substantial currency fluctuations.

---

## SQLite Database Architecture

The project separates customer identity management from product metadata and exchange-rate maintenance.

### Customer Resolution Database

```mermaid
erDiagram

    CUSTOMER_JOIN ||--o| CUSTOMER_IDENTITY : "source membership"
    CANONICAL_CUSTOMER ||--o{ CUSTOMER_IDENTITY : "canonical membership"
    CUSTOMER_JOIN ||--o{ MATCH_DECISION : "source candidate"
    CUSTOMER_JOIN ||--o{ MATCH_DECISION : "target candidate"

    CUSTOMER_JOIN {
        integer customer_row_id PK
        integer CustomerHKey
        string CustomerH
        string CatH
        integer TafzilS
        string CustomerS
        string CatS
        string MatchStatus
    }

    CANONICAL_CUSTOMER {
        integer canonical_customer_id PK
        string canonical_name
        string final_category
        string name_status
        string category_status
    }

    CUSTOMER_IDENTITY {
        integer customer_row_id PK
        integer canonical_customer_id FK
        string assigned_at
    }

    MATCH_DECISION {
        integer decision_id PK
        integer source_row_id FK
        integer candidate_row_id FK
        float fuzzy_score
        string decision
        string algorithm_version
    }
```

The customer database separates source records, canonical business identities, identity membership and matching decisions.

| Table | Responsibility |
|---|---|
| `customer_join` | Combined historical and operational source identities |
| `canonical_customer` | Resolved business customer entities |
| `customer_identity` | Persistent source-to-canonical membership |
| `match_decision` | Approved, rejected and unresolved matching decisions |

This design supports many source identities belonging to a single analytical customer without duplicating customer entities.

### Product Management Database

| Table | Responsibility |
|---|---|
| `product_s` | Snapshot of imported product master records |
| `product_category` | Maintained product classification attributes |
| `product_config` | Internal product-management configuration |
| `exchange_rates` | Monthly IRR-per-USD exchange rates |

Exchange rates use a composite primary key:

```sql
PRIMARY KEY (JalaliYear, JalaliMonth)
```

The schema constrains months to the range 1–12 and exchange rates to positive values.

The two SQLite databases operate as persistent business-maintenance layers between the source systems and the imported analytical model.

---

## DAX & Analytical Engineering

The analytical model contains **56 DAX measures** covering financial performance, quantity analysis, customer behavior, time intelligence, currency conversion and inventory intelligence.

### KPI Framework

| Analytical Domain | Implemented Metrics |
|---|---|
| Revenue | Gross Sales, Net Sales, Gross Returns |
| Quantity | Sales Quantity, Return Quantity, Net Quantity |
| Transactions | Invoice Count, Return Count |
| Customers | Active Customers, Last Purchase Date, Inactivity |
| Pricing | Average Selling Price, Average Order Value |
| Productivity | Units per Invoice |
| Discounts | Sales Discount, Return Discount, Net Discount, Discount Rates |
| Returns | Monetary and Quantity Return Rates |
| Growth | IRR, USD and Quantity YoY Growth |
| Currency | Monthly FX-adjusted Net Sales |
| Inventory | Stock Quantity, Estimated Inventory Value, Sales Velocity |
| Stock Coverage | Effective Sales Months, Monthly Sales, Estimated Coverage |

### Financial Measure Design

Sales and returns remain separate transactional facts.

Net financial and quantity measures are derived consistently through reusable DAX calculations.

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

```dax
Average Order Value =
DIVIDE(
    [Net Sales],
    [Invoice Count]
)
```

```dax
Average Selling Price =
DIVIDE(
    [Net Sales],
    [Net Quantity]
)
```

These are representative metric definitions, with exact measure naming maintained in the semantic model.

### DAX Engineering Techniques

- Filter context management.
- Row context and iterator functions.
- Context transition.
- Safe division and blank handling.
- Dynamic metric formatting.
- Relationship-aware calculations.
- Product-level aggregation before total calculation.
- Disconnected parameter filtering.
- Jalali-period comparison.
- Monthly currency conversion.

Centralized measure definitions allow analytical logic to be reused across multiple report pages without duplicating business calculations.

---

## Jalali Calendar & Currency Analytics

### Persian Calendar Time Intelligence

The business operates using the Jalali calendar.

The central `DimDate` table exposes Jalali year, month and reporting attributes while preserving Gregorian transaction dates.

This supports:

- Jalali year and month filtering.
- Chronological Persian-month sorting.
- Monthly and annual performance comparisons.
- Comparable-period growth calculations.
- Analysis relative to the latest loaded sales date.

Year-over-year calculations are designed around equivalent Jalali reporting periods rather than blindly shifting Gregorian dates.

### Monthly Currency Conversion

Nominal IRR revenue growth may be heavily influenced by currency depreciation.

The platform therefore reports financial performance in both IRR and USD.

The conversion is performed at monthly grain:

```text
Net Sales USD =
SUM(
    Monthly Net Sales IRR
    /
    Corresponding Monthly IRR-per-USD Rate
)
```

Annual revenue is not divided by an average annual exchange rate.

### Currency-Aware Growth Analysis

| Metric | Purpose |
|---|---|
| IRR Revenue Growth | Nominal local-currency performance |
| USD Revenue Growth | Currency-adjusted financial comparison |
| Quantity Growth | Changes in actual sales volume |

The implemented conversion logic also handles missing or invalid rates to avoid silently reporting incomplete USD totals for periods with relevant sales.

Independent edge-case regression testing remains part of release validation.

> USD conversion provides a currency-adjusted perspective, not a complete inflation or purchasing-power adjustment.

---

## Power BI Analytics Suite

### Ten Integrated Analytical Pages

The reporting layer translates the semantic model into ten business-oriented analytical views.

Each page focuses on a distinct management question while reusing the underlying dimensions, relationships and measures.

### 01 · Executive Overview

**A consolidated management view of business performance.**

- Revenue and sales volume.
- Gross and net sales.
- IRR and USD performance.
- Invoice and active customer counts.
- Average order value and selling price.
- Return and discount indicators.
- Jalali reporting-period filters.

**Management purpose:** understand overall commercial performance through a centralized KPI overview.

---

### 02 · Sales Analysis

**Historical and current sales behavior.**

- Monthly and annual sales trends.
- IRR and USD revenue.
- Sales quantity.
- Cross-year comparison.
- Seasonal sales patterns.

**Management purpose:** identify changes in business activity across reporting periods.

---

### 03 · Sales Growth

**Multi-perspective business growth analysis.**

- Net sales growth in IRR.
- Net sales growth in USD.
- Net quantity growth.
- Comparable Jalali reporting periods.

**Management purpose:** distinguish nominal revenue growth from currency-adjusted and volume-based performance.

---

### 04 · Sales Performance

**Commercial productivity and transaction economics.**

- Average invoice value.
- Average selling price.
- Units per invoice.
- IRR and USD performance indicators.
- Monthly and annual comparisons.

**Management purpose:** evaluate purchasing behavior, transaction value and sales productivity.

---

### 05 · Returns & Discounts

**Financial adjustments and sales-quality monitoring.**

- Monetary return rate.
- Quantity return rate.
- Sales discount rate.
- Net discount rate.
- Historical and monthly comparisons.

**Management purpose:** monitor the impact of returns and discounting on sales performance.

---

### 06 · Customer Performance

**Customer-level revenue and purchasing analysis.**

- Customer revenue contribution.
- Customer performance comparison.
- Customer classifications.
- Currency-aware purchasing metrics.

**Management purpose:** identify commercially important customers and evaluate customer-segment performance.

---

### 07 · Customer Inactivity

**Identification of customers who have stopped purchasing.**

This page uses a disconnected parameter table to control the inactivity range dynamically.

- Adjustable minimum and maximum inactivity days.
- Last recorded purchase date.
- Inactive customer count.
- Historical customer revenue.
- Detailed customer list.

```text
Selected Inactivity Range
             |
             v
Customer-Level Inactivity Calculation
             |
             v
Filtered KPIs and Customer Details
```

**Management purpose:** support targeted customer follow-up and reactivation opportunities.

---

### 08 · Product Performance

**Product, brand and category sales intelligence.**

- Product-level revenue comparison.
- Product rankings.
- Brand performance.
- Product category performance.
- Sales quantity and monetary indicators.

**Management purpose:** identify important products and evaluate the commercial contribution of the product portfolio.

---

### 09 · Inventory Overview

**Visibility into current stock and estimated inventory capital.**

- Top products by stock quantity.
- Top products by estimated inventory value.
- Estimated inventory value by brand.
- Estimated inventory value by category.

**Management purpose:** understand where inventory quantities and estimated inventory capital are concentrated.

---

### 10 · Stock Coverage

**Product-level inventory coverage and historical sales velocity.**

- Current stock.
- Historical net sales quantity.
- Effective analysis months.
- Average monthly sales.
- Estimated stock coverage.
- Last sales date.
- Estimated inventory value.
- Products with no positive net sales.

Products without positive net sales in the selected analytical period are surfaced at the beginning of the coverage table.

**Management purpose:** identify potential excess inventory and provide a foundation for future purchasing decisions.

---

## Inventory Intelligence

Inventory analysis combines current stock balances with historical product sales behavior.

### Estimated Inventory Valuation

Actual historical purchase cost is not yet incorporated into the V1.0 analytical model.

The implemented valuation uses an explicitly defined estimated-cost proxy:

```text
Estimated Unit Cost
    = Last Recorded Sales Unit Price × 0.60
```

```text
Estimated Inventory Value IRR
    = Current Stock × Estimated Unit Cost
```

USD valuation uses the exchange rate corresponding to the product's last recorded sales month.

```text
Estimated Inventory Value USD
    = Current Stock
      × Estimated Unit Cost IRR
      / Exchange Rate of Last Sales Month
```

Valuation is calculated at product grain before aggregation.

### Stock Coverage

The coverage model estimates how many months current inventory could support based on historical net sales.

```text
Average Monthly Sales
    = Net Quantity / Effective Sales Months

Estimated Stock Coverage
    = Current Stock / Average Monthly Sales
```

The analysis period starts in the corresponding Jalali month of year 1403 and ends at the latest loaded sales date.

For products introduced after the beginning of this period, the first recorded sale is used as the effective starting point.

This avoids automatically assigning the entire historical analysis window to recently introduced products.

### Interpretation and Limitations

| Limitation | Treatment |
|---|---|
| Actual purchase cost unavailable | Explicit estimated-cost proxy |
| Product has never been sold | No valid sales-based valuation |
| No valid last-sale exchange rate | USD valuation unavailable |
| No positive net sales in the period | Prioritized in coverage reporting |
| Historical stockout periods unavailable | Coverage remains an estimate |
| Supplier lead time unavailable | No automated reorder recommendation in V1.0 |

Estimated inventory value is not an accounting valuation.

Likewise, historical sales velocity does not necessarily represent unconstrained demand when products have experienced extended stockouts.

These limitations are retained explicitly to support responsible business interpretation.

---

## Engineering Design Decisions

The project emphasizes maintainability and analytical consistency through deliberate architectural choices.

| Decision | Engineering Rationale |
|---|---|
| Separate source and semantic layers | Reduce reporting dependency on individual source formats |
| Preserve invoice header and line grain | Avoid unnecessary transaction-level duplication |
| Maintain separate sales and return facts | Support consistent return and net-sales calculations |
| Use canonical customer identities | Preserve longitudinal customer analysis |
| Review fuzzy candidates manually | Reduce uncontrolled identity merges |
| Persist mappings in SQLite | Retain human decisions across processing cycles |
| Separate product metadata maintenance | Avoid modifying operational ERP master records |
| Maintain FX outside transaction facts | Centralize currency-rate management |
| Use a shared Jalali calendar | Ensure consistent business-period analysis |
| Use disconnected analytical parameters | Enable flexible user-controlled calculations |
| Separate current inventory from sales history | Preserve meaningful stock and transaction semantics |
| Use PBIP project architecture | Support text-based report and semantic-model versioning |

---

## Data Quality & Validation

### Implemented Controls

- Standardized data types and business keys.
- Persian-language normalization.
- Explicit duplicate-resolution rules.
- Persistent customer identity membership.
- Human-reviewed ambiguous matching decisions.
- Separate transaction and return conventions.
- Centralized calendar logic.
- Positive exchange-rate constraints.
- Missing-rate handling in relevant financial calculations.
- Explicit inventory valuation assumptions.
- Safe division and blank-value handling in analytical measures.

### Validation Status

The analytical calculations and model structure have been reviewed during development and accepted by the project owner for the current MVP.

The following remain part of formal release validation:

- Independent source-level reconciliation.
- Comprehensive matching-quality regression tests.
- Historical key-stability checks.
- Refresh and failure-recovery testing.
- Calendar boundary and FX edge-case testing.
- Final navigation and visual verification.

The distinction between implemented functionality and independently verified production readiness is maintained throughout the project.

---

## Technology Stack

| Layer | Technologies |
|---|---|
| **Operational Data** | Sepidar ERP, Microsoft SQL Server |
| **Historical Data** | Microsoft Excel |
| **Data Transformation** | Power Query, M Language |
| **Data Engineering** | Python, SQL, SQLite |
| **Master Data Management** | Streamlit, SQLite |
| **Entity Resolution** | Exact Matching, Weighted Fuzzy Matching, Human Review |
| **Semantic Modeling** | Dimensional Modeling, Fact–Dimension Architecture |
| **Analytical Engineering** | DAX, Filter Context, Time Intelligence |
| **Visualization** | Microsoft Power BI Desktop |
| **Project Architecture** | PBIP, Text-based Model and Report Definitions |
| **Version Control** | Git, GitHub |

---

## Project Structure

The local development project follows a modular directory structure.

```text
powerbi-sales-intelligence/
│
├── Design/
│   └── Report themes and visual assets
│
├── Documentation/
│   ├── Project blueprint
│   ├── Architecture documentation
│   └── Technical project records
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
│   ├── customer_matching_app.py
│   ├── manual_matching_core.py
│   ├── source_sync.py
│   ├── product_sync.py
│   ├── product_refresh_step.py
│   │
│   └── pages/
│       ├── 1_Manual_Matching.py
│       ├── 2_Customer_Category_Editor.py
│       ├── 3_Product_Category_Editor.py
│       └── 4_Exchange_Rate_Editor.py
│
├── SQL/
│   └── Database resources and local data stores
│
├── Source_Data/
│   └── Private source inputs
│
├── .gitignore
└── README.md
```

This structure represents the local implementation architecture. Not all operational files or data stores are intended for public distribution.

---

## Release Status

### V1.0 — Analytics MVP

| Workstream | Status |
|---|:---:|
| Historical and operational data integration | ✅ Implemented |
| Customer identity resolution | ✅ Implemented |
| Fuzzy matching application | ✅ Implemented |
| Manual matching application | ✅ Implemented |
| Customer category editor | ✅ Implemented |
| Product category editor | ✅ Implemented |
| Exchange rate editor | ✅ Implemented |
| Persistent SQLite architecture | ✅ Implemented |
| Semantic data model | ✅ Implemented |
| DAX analytical layer | ✅ Implemented |
| Jalali calendar and currency analytics | ✅ Implemented |
| Ten analytical report pages | ✅ Implemented |
| Estimated inventory valuation | ✅ Implemented |
| Stock coverage analysis | ✅ Implemented |
| Core business calculation review | ✅ Accepted by project owner |
| Final report design and visual verification | 🔶 In progress |
| Independent regression and reconciliation testing | 🔶 Partially completed |
| Public reproducible demo package | ⏳ Pending |
| Public release tag | ⏳ Pending |

The core analytical implementation is complete locally.

The current milestone focuses on documentation, final presentation, validation and preparation of a privacy-safe public release.

---

## Data Privacy & Reproducibility

This project was developed using real operational business requirements and private source data.

The public repository must not expose:

- Customer identities or personal information.
- Confidential transaction records.
- Actual business revenue and inventory values.
- Production database connection details.
- Authentication credentials.
- Operational SQLite databases containing private data.
- Imported Power BI caches containing confidential records.

Public demonstrations will use sanitized or synthetic datasets.

The private implementation requires Power BI Desktop, a configured Python environment, the supporting SQLite databases and authorized access to its source systems.

A standalone public demo and reproducible setup instructions are planned as part of release packaging.

---

## Development Roadmap

The project follows an incremental release strategy.

Each release extends the analytical foundation rather than rebuilding the platform from scratch.

```mermaid
flowchart LR

    A["V1.0<br/>Analytics MVP"] --> B["V2.0<br/>Advanced BI"]

    B --> C["V3.0<br/>Predictive & Prescriptive"]

    C --> D["V4.0<br/>Enterprise Intelligence"]

    style A fill:#DCFCE7,stroke:#16A34A,color:#14532D
    style B fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A
    style C fill:#EDE9FE,stroke:#7C3AED,color:#4C1D95
    style D fill:#F1F5F9,stroke:#64748B,color:#334155
```

### V1.0 — Analytics MVP

**Core implementation completed locally**

- Hybrid historical and ERP integration.
- Customer entity resolution.
- Persistent master-data management.
- Multi-fact semantic modeling.
- Core DAX KPI framework.
- Jalali time intelligence.
- Currency-aware analytics.
- Executive, sales, customer and product intelligence.
- Estimated inventory valuation.
- Stock coverage analysis.
- Ten integrated analytical report pages.

### V2.0 — Advanced Business Intelligence

**Planned**

- RFM customer segmentation.
- Customer cohort and retention analysis.
- Customer concentration risk.
- Advanced churn and reactivation analysis.
- ABC / XYZ product classification.
- Pareto and product contribution analysis.
- Price–Volume–Mix decomposition.
- Product momentum analysis.
- Historical inventory reconstruction.
- Cost-based profitability analytics.
- Independent customer-mapping refresh improvements.
- Advanced data-quality and refresh controls.

### V3.0 — Predictive & Prescriptive Analytics

**Planned**

- SKU-level demand forecasting.
- Statistical and machine-learning model comparison.
- Temporal backtesting.
- Forecast accuracy and bias monitoring.
- Stockout-risk prediction.
- Safety stock calculations.
- Reorder point estimation.
- Recommended purchasing quantities.
- Scenario analysis and decision support.

### V4.0 — Enterprise Sales Intelligence

**Planned**

- Automated data pipelines.
- Refresh orchestration.
- Failure monitoring and recovery.
- Supplier and purchasing intelligence.
- Inventory optimization.
- Row-level security.
- Semantic model performance optimization.
- Deployment and operational monitoring.
- Enterprise decision-support workflows.

---

## Skills Demonstrated

<table>
<tr>
<td valign="top" width="50%">

### Data Engineering

- Multi-source data integration
- SQL Server and ERP connectivity
- ETL and schema standardization
- Power Query and M
- Python data-processing workflows
- SQLite relational database design
- Persistent entity mappings
- Data quality controls

</td>
<td valign="top" width="50%">

### Analytics Engineering

- Multi-fact dimensional modeling
- Conformed dimensions
- Transaction-grain management
- Relationship architecture
- Advanced DAX
- Filter context management
- Time intelligence
- Currency-aware calculations

</td>
</tr>

<tr>
<td valign="top" width="50%">

### Master Data Management

- Customer entity resolution
- Weighted fuzzy matching
- Human-in-the-loop workflows
- Canonical identity management
- Product classification
- Interactive Streamlit applications
- Persistent business decisions

</td>
<td valign="top" width="50%">

### Business Intelligence

- Executive KPI design
- Financial performance analytics
- Customer intelligence
- Product intelligence
- Inventory valuation
- Stock coverage analysis
- Business requirement translation
- Decision-support design

</td>
</tr>
</table>

---

## Project Philosophy

```text
Raw Data
    ↓
Reliable Data Integration
    ↓
Consistent Business Identities
    ↓
Structured Semantic Model
    ↓
Reusable Analytical Measures
    ↓
Business Intelligence
    ↓
Predictive Decision Support
```

The project is designed to evolve from descriptive reporting into a comprehensive sales and inventory intelligence platform.

Its foundation emphasizes consistent business definitions, maintainable data architecture and transparent analytical assumptions.

---

<div align="center">

## Author

### Amir Arzisoltan

**Data Analytics | Data Engineering | Business Intelligence**

Power BI · Python · SQL · Semantic Modeling · Analytics Engineering

[![GitHub](https://img.shields.io/badge/GitHub-amirarzy-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/amirarzy)

<br>

---

**SPORTKALA | Sales Intelligence**

*From fragmented data to reliable analytics — from analytics to informed business decisions.*

</div>
