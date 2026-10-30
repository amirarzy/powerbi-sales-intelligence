<div align="center">

# 📊 Power BI Sales Intelligence

### End-to-End Sales Analytics & Semantic Modeling Project

**Power BI · Power Query · SQL Server · Sepidar ERP · Excel · Data Modeling · Entity Resolution**

<br>

![Power BI](https://img.shields.io/badge/Power_BI-Sales_Intelligence-F2C811?logo=powerbi&logoColor=black)
![SQL Server](https://img.shields.io/badge/SQL_Server-Sepidar_ERP-CC2927?logo=microsoftsqlserver&logoColor=white)
![Power Query](https://img.shields.io/badge/Power_Query-Data_Preparation-217346?logo=microsoftexcel&logoColor=white)
![Excel](https://img.shields.io/badge/Excel-Historical_Data-217346?logo=microsoftexcel&logoColor=white)
![Status](https://img.shields.io/badge/Status-In_Development-orange)
![GitHub](https://img.shields.io/badge/GitHub-Portfolio_Project-181717?logo=github&logoColor=white)

<br>

> A real-world Power BI portfolio project that combines historical Excel data with current Sepidar ERP data, resolves customer and product identities, and builds a clean analytical model for sales, returns, customers, products, and inventory.

### 🚧 Current Phase: Customer Master Preparation

</div>

---

## 📌 Project Overview

**Power BI Sales Intelligence** is a real-world analytics project built around operational sales data from SportKala.

The project is designed to go beyond dashboard creation. It focuses on the full analytical workflow:

```text
Source Data
   ↓
Power Query Staging
   ↓
Cleaning & Standardization
   ↓
Entity Resolution
   ↓
Unified Dimensions & Facts
   ↓
Semantic Model
   ↓
DAX Measures
   ↓
Power BI Reports
```

The project currently combines:

- historical Excel data
- current Sepidar SQL Server data
- customer normalization
- product classification
- customer/category cleanup
- duplicate resolution
- current inventory data
- future exact and fuzzy customer matching
- dimensional modeling
- DAX and KPI design
- Power BI reporting

---

# 🏗️ Architecture

```mermaid
flowchart TD

    A["📄 Historical Excel<br/>Data through 1402"] --> C["🧹 Power Query<br/>Cleaning & Standardization"]

    B["🛢️ Sepidar SQL Server<br/>Data from 1403 onward"] --> C

    C --> D["👥 Entity Resolution<br/>Customers & Products"]

    D --> E["🧱 Unified Dimensions<br/>Customer · Product · Group · Date"]

    D --> F["📦 Unified Facts<br/>Sales · Returns · Inventory"]

    E --> G["⭐ Power BI Semantic Model"]
    F --> G

    G --> H["📐 DAX Measures & KPIs"]
    H --> I["📊 Power BI Reports"]
```

---

# 🔄 Source Strategy

The project intentionally uses a hybrid source architecture.

Historical records are read from Excel, while newer operational records are read directly from Sepidar SQL Server.

```text
Historical Excel (<= 1402)
          |
          +------> Power Query Staging
                          |
Sepidar SQL (>= 1403) ----+
                          |
                          v
                Unified Analytical Model
```

The final semantic model will **not** maintain separate historical and Sepidar branches.

Historical and current sources are treated as staging layers that ultimately feed common dimensions and fact tables.

---

# 📂 Project Structure

```text
PowerBI_Sales_Intelligence/
│
├── Documentation/
├── Evidence/
├── Mapping/
├── PowerBI/
├── Project_Docs/
├── Python/
├── SQL/
│
└── Source_Data/
    └── Historical_Excel/
        └── total sales-v2.xlsx
```

The historical Excel source is treated as **immutable raw data**.

Cleaning, standardization, mapping, and customer-resolution logic are implemented downstream in Power Query rather than by manually changing the source workbook.

---

# 🛢️ Sepidar SQL Server

Current connection:

```text
Server: 192.168.1.6,51731
Database: Sepidar01
Instance: SEPIDAR
```

Key Sepidar objects identified so far:

| Domain | Main Source |
|---|---|
| Customers | `GNR.vwParty` |
| Customer Groups | `GNR.Grouping`, `GNR.vwGrouping` |
| Products | `INV.Item`, `INV.ItemCategory` |
| Sales | `SLS.Invoice`, `SLS.InvoiceItem`, `SLS.vwInvoice`, `SLS.vwInvoiceItem` |
| Returns | `SLS.ReturnedInvoice`, `SLS.ReturnedInvoiceItem` |
| Inventory | `INV.vwItemStockSummary` |

---

# 🧱 Target Semantic Model

The planned semantic model follows a dimensional structure.

```mermaid
flowchart LR

    A["DimCustomerGroup"] --> B["DimCustomer"]

    B --> C["FactSales"]
    B --> D["FactReturns"]

    E["DimProduct"] --> C
    E --> D
    E --> F["FactInventory"]

    G["DimDate"] --> C
    G --> D
    G --> F
```

Planned analytical tables:

```text
DimDate
DimCustomer
DimCustomerGroup
DimProduct

FactSales
FactReturns
FactInventory
```

Possible later extensions:

```text
FactInventorySnapshot
FactPurchases
DimSupplier
Forecast / Reorder tables
```

---

# 📦 Product Model

Product master data is sourced from Sepidar:

```text
INV.Item
```

Historical product classification data was previously stored in Excel.

To remove the ongoing dependency on that workbook, the classification mappings were embedded into Power Query using M `#table`.

Current product-related model objects include:

```text
ProductS
ProductCategory
ProductCategoryRoot
Stock
```

Product classification currently includes:

```text
ProductCode
CategoryLevel2
Brand
ProfitabilityLevel
```

Category hierarchy:

```text
Category Level 1
        ↓
Category Level 2
```

Brand and profitability remain separate classification dimensions/attributes rather than being part of the category hierarchy.

---

# 👥 Historical Customer Pipeline

Historical customer preparation is the current active development phase.

The input comes from:

```text
customers sheet
+
SalesItemH
```

Some customers appear in historical sales transactions but not in the original customer sheet.

These customers are automatically appended in Power Query.

```mermaid
flowchart TD

    A["customers sheet"] --> C["CustomerH"]
    B["SalesItemH"] --> D["Find Missing Customers"]
    D --> C

    C --> E["Normalize Customer Name"]
    E --> F["Standardize Category"]
    F --> G["Resolve Known Conflicts"]
    G --> H["Remove Duplicates"]
    H --> I["Clean Historical Customer Master"]
```

---

# 🧹 Customer Name Normalization

Historical customer names are standardized to match Sepidar's observed Persian/Arabic character style.

Current customer-name normalization includes:

```text
ی -> ي
ى -> ي
ک -> ك
```

Additional cleanup:

```text
NBSP -> normal space
ZWNJ -> normal space
LRM / RLM -> removed
leading/trailing spaces -> removed
multiple spaces -> collapsed
```

The following transformations are intentionally **not** applied:

```text
آ <-> ا
ه <-> ة
ئ <-> ي
ؤ <-> و
parentheses removal
internal hyphen removal
Latin text modification
```

These could change customer identity and are therefore excluded from the safe normalization stage.

---

# 🏷️ Historical Customer Type

Historical customer-name prefixes are separated before later matching.

Recognized values:

```text
مشتري متفرقه ورزشي
مشتري متفرقه
مشتري سايت
عادي
```

The normalization function produces:

```text
CustomerType
CustomerNameNormalized
```

A trailing dash is intentionally preserved because it may distinguish two historical identities.

---

# 🧽 Customer Category Standardization

Customer categories are standardized before duplicate removal.

Unlike customer-name normalization, the final **category values use Persian characters**.

Character normalization:

```text
ك -> ک
ي -> ی
ى -> ی
```

Current business rules include:

```text
باشگاه جيم                 -> باشگاه جیم
فروشگاه الكترونيك         -> فروشگاه الکترونیک
كلینیك حیوانات            -> کلینیک حیوانات
مهدكودك                    -> مهد کودک
پزشك ورزشی                 -> پزشک ورزشی

دانشگاه                    -> مرکز آموزشی
مركز آموزشی                -> مرکز آموزشی

مركز درمانی                -> درمانگاه
مرکز درمانی                -> درمانگاه

مصرف كننده فيزيوتراپي     -> مصرف کننده
مصرف كننده ورزشی           -> مصرف کننده
مصرف كننده پزشكی           -> مصرف کننده

نمایشگاه و كنگره           -> نمایشگاه
```

Other values are normalized without changing their business meaning.

Examples:

```text
شركت -> شرکت
دیجیكالا -> دیجیکالا
باشگاه بسكتبال -> باشگاه بسکتبال
مصرف كننده -> مصرف کننده
هیئت پزشكی ورزشی -> هیئت پزشکی ورزشی
```

`مصرف کننده سایت` and `مصرف کننده اینستاگرام` remain separate categories.

---

# ♻️ Duplicate Resolution

Duplicate removal is performed only after customer-name and category cleanup.

Safe duplicate logic:

```text
CustomerNameNormalized
+
Standardized Category
```

Example:

```text
علی رضایی | فروشگاه
علی رضایی | فروشگاه
```

becomes:

```text
علی رضایی | فروشگاه
```

But:

```text
علی رضایی | فروشگاه
علی رضایی | مصرف کننده
```

is treated as a category conflict rather than being blindly removed.

---

# 🧩 One-Time Historical Conflict Resolution

A small set of historical customers had multiple conflicting categories.

Because the number of conflicts was limited, these cases were reviewed manually and resolved inside the existing `CustomerH` Power Query.

No additional permanent model table was introduced for this one-time cleanup.

Current reviewed cases include:

```text
كاوش درمان راسا
آرش محمدي
سيروان قرباني پور
نگين ميري
عليرضا نظري
فريد صفايي فرد
ميلاد يزدان پناه
مهدي قليچ خاني
لوزي شاپ
توسعه آوران تجارت آروين
غزل ليمويي
فروشگاه ماي كليك
آقاي باقري
الهام كريمي
عرفان حسيني (تجهيزات پزشكي عرفان طب)
```

The result is a historical customer master intended to contain:

```text
One row per CustomerNameNormalized
```

---

# 🧠 Default Category Rule

After category cleanup and explicit conflict resolution:

```text
If Category is blank
AND
CustomerType <> عادي

Then:
Category = مصرف کننده
```

Current category priority:

```text
1. Explicit manual conflict decision
2. Existing cleaned category
3. Non-normal customer with blank category -> مصرف کننده
4. Otherwise null
```

---

# 🔍 Customer Entity Resolution — Next Phase

The cleaned `CustomerH` table is **not yet the final customer dimension**.

It will next be matched against Sepidar customers in `CustomerS`.

Planned matching sequence:

```mermaid
flowchart TD

    A["CustomerH<br/>Historical Unique Customers"] --> C["Exact Match"]
    B["CustomerS<br/>Sepidar Customers"] --> C

    C --> D{"Matched?"}

    D -->|Yes| E["Approved Identity Match"]
    D -->|No| F["Fuzzy Candidate Matching"]

    F --> G["Human Review"]
    G --> H["Approved Mapping"]

    E --> I["Unified Customer Identity"]
    H --> I

    I --> J["DimCustomer"]
```

Important design principle:

**Fuzzy matching will never run on transaction rows.**

It will operate only on unique customer identities.

Planned sequence:

```text
Normalize
   ↓
Deduplicate
   ↓
Exact Match
   ↓
Fuzzy Match only Unmatched
   ↓
Human Review
   ↓
Persist Approved Mapping
```

Approved mappings should be retained so that previously resolved identities are not repeatedly recalculated on every refresh.

---

# 🔑 Customer Key Design

Sepidar's:

```text
DLCode
```

is a business key, not the permanent analytical key for the unified customer dimension.

The future model will create an internal:

```text
CustomerKey
```

This will allow one analytical customer identity to connect to:

```text
Historical Excel identity
Sepidar identity
Aliases
Approved fuzzy mappings
```

---

# 🧾 Sales & Returns Design

Target sales grain:

```text
One row per invoice line
```

Target return grain:

```text
One row per returned invoice line
```

Sales and returns will remain separate fact tables.

Later DAX logic will calculate measures such as:

```text
Net Sales = Sales - Returns
```

Header and line tables are treated as staging sources and will be merged before loading the final fact structure.

---

# 📊 Inventory

Current inventory source:

```text
INV.vwItemStockSummary
```

Observed fields include:

```text
FiscalYearRef
ItemCode
ItemRef
ItemStockSummaryID
ItemTitle
Quantity
StockRef
```

Observed fiscal-year references:

```text
6  -> 1403
8  -> 1404
10 -> 1405
```

Current-stock logic should dynamically use the latest fiscal year.

Example Power Query logic:

```powerquery
Table.SelectRows(
    PreviousStep,
    each [FiscalYearRef] = List.Max(PreviousStep[FiscalYearRef])
)
```

Historical inventory analysis will require a later snapshot strategy.

---

# 🧠 Power Query vs DAX Responsibilities

The project intentionally separates transformation logic from analytical logic.

## Power Query / M

Used for:

```text
Source ingestion
Cleaning
Standardization
Appending
Merging
Deduplication
Entity preparation
Mapping
```

## DAX

Planned for:

```text
Measures
KPIs
Filter context
Time intelligence
Sales analysis
Return analysis
Inventory analysis
Customer analysis
Product analysis
```

---

# 🧪 Engineering Principles

### Raw sources remain immutable

Historical Excel is treated as source data and is not manually rewritten for cleansing decisions.

### Transformations are reproducible

Cleaning rules are implemented in Power Query.

### Entity matching is performed on dimensions

Customer matching is performed on unique customer identities rather than sales rows.

### Exact matching comes before fuzzy matching

Fuzzy matching is reserved for unresolved identities only.

### Human-reviewed fuzzy matches must persist

Approved mappings should become durable identity decisions.

### Staging and semantic layers are separated

Intermediate Power Query objects may remain with:

```text
Enable Load = Off
```

Only analytical tables should be loaded into the final semantic model.

---

# ✅ Current Progress

| Capability | Status |
|---|:---:|
| Project folder structure | ✅ |
| Historical Excel connection | ✅ |
| Sepidar SQL Server connection | ✅ |
| Sepidar schema discovery | ✅ |
| Product master setup | ✅ |
| Product category hierarchy | ✅ |
| Current inventory source | ✅ |
| Historical customer completion from sales | ✅ |
| Historical customer-name normalization | ✅ |
| Historical category standardization | ✅ |
| Historical duplicate cleanup | ✅ |
| Known category-conflict resolution | ✅ |
| Historical customer output validation | 🚧 |
| Sepidar customer normalization | ⏳ |
| Exact historical ↔ Sepidar matching | ⏳ |
| Fuzzy customer matching | ⏳ |
| Persistent identity mapping | ⏳ |
| Final `DimCustomer` | ⏳ |
| Unified `FactSales` | ⏳ |
| `FactReturns` | ⏳ |
| `DimDate` | ⏳ |
| DAX KPI layer | ⏳ |
| Final dashboard/report layer | ⏳ |

---

# 🗺️ Roadmap

## Phase 1 — Historical Preparation

```text
Historical Excel
→ Customer cleanup
→ Product classification
→ Sales staging
```

**Status:** mostly complete.

## Phase 2 — Sepidar Standardization

```text
CustomerS
ProductS
SalesS / SalesItemS
ReturnedS / ReturnedItemS
Stock
```

## Phase 3 — Customer Identity Resolution

```text
Exact matching
→ Unmatched pool
→ Fuzzy candidate generation
→ Human approval
→ Persistent mapping
→ CustomerKey
```

## Phase 4 — Unified Facts

```text
FactSales
FactReturns
FactInventory
```

## Phase 5 — Semantic Model

```text
DimDate
DimCustomer
DimCustomerGroup
DimProduct
Relationships
Cardinality validation
```

## Phase 6 — DAX & Reporting

```text
Sales KPIs
Returns KPIs
Customer KPIs
Product KPIs
Inventory KPIs
Time intelligence
Executive dashboards
```

---

# 🛠️ Technology Stack

<div align="center">

| Area | Technology |
|---|---|
| 📊 BI | Microsoft Power BI |
| 🧹 Data Preparation | Power Query / M |
| 🛢️ Operational Database | Microsoft SQL Server |
| 🧾 ERP | Sepidar |
| 📄 Historical Source | Microsoft Excel |
| 📐 Analytics | DAX |
| 🐍 Supporting Automation | Python |
| 🧱 Modeling | Dimensional / Star Schema |
| 👥 Identity Resolution | Exact + Fuzzy Matching |
| 🌳 Version Control | Git / GitHub |

</div>

---

# 💼 Skills Demonstrated

```text
Power BI
Power Query / M
SQL Server
Data Cleaning
Data Standardization
Data Modeling
Dimensional Modeling
Entity Resolution
Fuzzy Matching Design
Business Rule Implementation
ERP Data Integration
Historical / Current Data Integration
Data Quality
Semantic Modeling
DAX
Git
```

---

# 🔮 Planned Enhancements

Future project phases will add:

- exact customer matching with Sepidar
- fuzzy candidate generation
- persistent approved mappings
- unified customer keys
- unified historical/current sales
- return integration
- historical inventory snapshots
- DAX KPI layer
- executive sales dashboard
- customer analysis
- product analysis
- inventory analysis
- project evidence and validation screenshots

---

<div align="center">

## 👤 Author

### Amir Arzy

**Data Analyst / Data Engineer**

Power BI · SQL · Python · Data Modeling · Analytics Engineering

<br>

**Power BI Sales Intelligence — Real-World End-to-End Analytics Project**

</div>
