# 📊 Power BI Dashboard – Build Guide

This folder has everything you need to build the **Global Literacy & Education Trends** dashboard in
**Power BI Desktop** (free, Windows), in about 45–60 minutes.

| File | Purpose |
|---|---|
| `data/dim_country.csv` | Country dimension: `iso_code` (key), `country`, `region` |
| `data/dim_year.csv` | Year dimension: `year` (key), `decade`, `period_5y` |
| `data/literacy_rates.csv` | Fact: adult and youth literacy, gender gap, growth rate |
| `data/illiteracy_population.csv` | Fact: illiteracy %, literate and illiterate head-counts |
| `data/gdp_schooling.csv` | Fact: GDP per capita, years of schooling, education index |
| `data/literacy_projection.csv` | Fact: linear-trend literacy forecast up to 2040 |
| `data/query_outputs/Q01…Q13_*.csv` | Outputs of the 13 SQL queries (one visual each) |
| `DAX_measures.dax` | All measures, ready to paste |
| `theme_global_literacy.json` | Colour theme that matches the Streamlit app |

> To regenerate the files after the data changes, run `python src/powerbi_export.py`.

---

## Step 1 – Load the data
**Option A: CSV (easiest)**
1. Open Power BI Desktop and go to **Home → Get data → Text/CSV**.
2. Load each file in `powerbi/data/`. For each one, click **Load**.
   * Tip: use **Get data → Folder** on `powerbi/data/query_outputs` to bring in all 13 query outputs. Or load only the ones you want to show.
3. In **Transform data**, check the column types:
   * `year` should be **Whole number**.
   * Rates, GDP and the index columns should be **Decimal number**.
   * `schooling_interpolated` should be **True/False**.
   * Head-counts should be **Whole number**.

**Option B: live MySQL connection**
1. Load the database first with `python src/database.py --mysql` (see the main README).
2. In Power BI, go to **Get data → MySQL database**. Enter server `localhost` and database `literacy_db`, then select the 3 tables.
3. The MySQL tables still contain `country` and `region`. Still load `dim_country.csv` and `dim_year.csv` and build the same relationships.

> If the MySQL connector errors with a missing driver, install **MySQL Connector/NET**.

## Step 2 – Model view: relationships
Open **Model view** and drag fields to create these relationships. All are *many-to-one*, with a **single** filter direction from the dimension to the fact table:

```
dim_country[iso_code] 1 ──► * literacy_rates[iso_code]
dim_country[iso_code] 1 ──► * illiteracy_population[iso_code]
dim_country[iso_code] 1 ──► * gdp_schooling[iso_code]
dim_country[iso_code] 1 ──► * literacy_projection[iso_code]
dim_year[year]        1 ──► * literacy_rates[year]
dim_year[year]        1 ──► * illiteracy_population[year]
dim_year[year]        1 ──► * gdp_schooling[year]
dim_year[year]        1 ──► * literacy_projection[year]
```
* Set `dim_country[region]` → **Data category = Continent**.
* Set `dim_country[country]` → **Data category = Country/Region** (this makes maps work).
* Mark `dim_year[year]` as **Don't summarize**.
* Format the head-count columns as whole numbers with a thousands separator.

## Step 3 – Measures and theme
1. Go to **Home → Enter data**, name the table `_Measures`, and click **Load**.
2. Select `_Measures` and click **New measure**. Paste the measures from `DAX_measures.dax` one at a time.
3. Set formats:
   * `%` measures: Decimal, 1 place.
   * `Illiterate People (Latest)`: whole number, display units = Millions.
4. Go to **View → Themes → Browse for themes** and choose `theme_global_literacy.json`.

## Step 4 – Report pages
Use a 16:9 canvas. Put the same slicers on every page with **View → Sync slicers**:
* **Year range:** `dim_year[year]`, using the *Between* slicer style.
* **Region:** `dim_country[region]`, as a dropdown with multi-select.
* **Country:** `dim_country[country]`, as a dropdown with search.

### Page 1 – Global Overview
```
┌──────────────────────────────────────────────────────────────────────┐
│ Title + Selected Year Label                [Year] [Region] [Country] │
├────────────┬────────────┬────────────┬────────────┬──────────────────┤
│ Countries  │ Adult Lit. │ Illiterate │ Avg School │ Avg Education    │  ← 5 Cards
│            │ % (Latest) │ People     │ (Bench.)   │ Index            │
├────────────┴────────────┴────────────┼────────────┴──────────────────┤
│ Filled map: country, colour by       │ Stacked area: Literate People │
│ Adult Literacy % (Latest)            │ vs Illiterate People by year  │
├──────────────────────────────────────┼───────────────────────────────┤
│ Clustered bar: Avg Adult Literacy %  │ Line: Avg Schooling (Bench.)  │
│ by region (Q3)                       │ by year, legend = region      │
└──────────────────────────────────────┴───────────────────────────────┘
```
* **Filled map:**
  * Location = `dim_country[country]`.
  * Colour → **fx** → *Field value* = `Literacy Colour`. Or use a gradient on `Adult Literacy % (Latest)`.
* **Stacked area:** X axis = `dim_year[year]`; values = `Literate People` and `Illiterate People`. This covers *Visualization idea 1: trend of literate vs illiterate population*.

### Page 2 – Literacy, Gender & Generations
* **Line chart: gender gap trend.**
  * X axis = `dim_year[period_5y]`.
  * Y axis = `Gender Gap (pp)`.
  * Legend = `region`.
  * Covers *idea 3*.
* **Clustered bar: widest gaps.**
  * Axis = `country`.
  * Values = `Avg Youth Male %` and `Avg Youth Female %`.
  * Filter: **Top N = 15** by `Gender Gap (pp)`.
* **Scatter: adult vs youth (idea 2).**
  * X = `Adult Literacy % (Latest)`.
  * Y = `Avg Youth Literacy %`.
  * Details = `country`; legend = `region`.
  * Add an **Analytics → Constant line** at 0 as a visual guide. The 45° line can be shown with an x=y reference line, or just described.
* **Table: fastest improvers vs stagnation (idea 1b).**
  * Columns = `country` and `Avg Literacy Growth (pp/yr)`.
  * Sort descending, then add a second copy sorted ascending.
* **Table: Q2 output** (`Q02_…csv`), titled *Female youth literacy < 80%*.

### Page 3 – Economy & Schooling
* **Scatter: literacy vs GDP (idea 4).**
  * X = `Avg GDP per Capita` (format the X axis as **Log** scale).
  * Y = `Avg Literacy % (all sources)`.
  * Size = `Illiterate People`; details = `country`; legend = `region`.
  * Add **Analytics → Trend line**.
  * Use the play axis = `dim_year[year]` to animate.
* **Scatter: schooling vs literacy (idea 5).**
  * X = `Avg Years of Schooling`.
  * Y = `Avg Literacy % (all sources)`.
  * Filter `schooling_interpolated = False`.
* **Bar: Q8 output.** Rank by GDP per schooling year (2020), Top 15.
* **Table: Q7 output** (schooling > 7 and GDP < 5000) and **Q10 output** (high GDP but < 6 years of schooling).
* **Line + clustered column: Q12 output** for India.
  * Column = `gdp_growth_pct`.
  * Line = `adult_literacy_rate`.
  * X = `year`.

### Page 4 – Illiteracy, Rankings & Outlook
* **Treemap: illiteracy and population size (idea 8).**
  * Group = `country`; values = `Illiterate People (Latest)`.
  * Tooltip = `Avg Illiteracy %`.
* **Matrix heatmap: rankings (idea 6).**
  * Rows = `country`.
  * Values = `Adult Literacy % (Latest)`, `Avg Youth Literacy %`, `Avg Illiteracy %`.
  * **Conditional formatting → Background colour** on each value: green = high literacy, red = high illiteracy.
  * Add a **Top N** filter of 20 using `Adult Literacy Rank`.
* **Matrix: regional patterns (idea 7).**
  * Rows = `region`; columns = `dim_year[decade]`.
  * Values = `Avg Literacy % (all sources)`, with background colour scale.
* **Line chart: projections (idea 9).**
  * X = `dim_year[year]`.
  * Values = `Avg Literacy % (all sources)` (actual) and `Projected Literacy %` (dashed: Format → Lines → Line style → Dashed).
  * Country slicer preset to India, Pakistan, Nigeria, Bangladesh.
* **Line chart: conflict and crises (idea 10).**
  * Filter country to Afghanistan, Syria, Iraq, Yemen and Venezuela.
  * Y = `Avg Literacy % (all sources)`, plus a second chart with `Avg GDP per Capita`.
* **Bar: Q6 output.** Top 10 largest illiterate populations.

### Page 5 (optional) – SQL Query Results
One visual per `query_outputs` file (a table or bar chart), titled with the question number. This covers *"Create visuals for outputs of SQL queries"*.

## Step 5 – Finishing touches
* **Navigation:** go to **Insert → Buttons → Navigator → Page navigator** and place it on every page.
* **Tooltips:** add `country`, `region` and the latest-year measures to visual tooltips.
* **Interactions:** use **Format → Edit interactions** so the map cross-filters the other visuals on Page 1.
* **Footnote text box:** *"Source: Our World in Data (UNESCO, World Bank, UN WPP). Literacy surveys are irregular; schooling interpolated between 5-year benchmarks; head-counts = illiteracy % × population 15+."*
* **Save and share:**
  * Save as `powerbi/Global_Literacy_Dashboard.pbix` and commit it to the repo.
  * Export a PDF or screenshots into `reports/figures/powerbi_*.png` for the README.
  * Optionally **Publish** to the Power BI Service.

## What to expect (sanity checks)
| Measure (no filters) | Expected value |
|---|---|
| Countries | 213 |
| Illiterate People (Latest) | ≈ 686 M |
| Adult Literacy % (Latest), Africa | ≈ 68.7 % |
| Adult Literacy % (Latest), Europe | ≈ 98.3 % |
| Avg Schooling (Benchmark Years), 2020 | ≈ 9.35 years |
| Illiterate People (Latest), India | ≈ 197 M |

If your numbers differ a lot, check that:
* the relationships go from dimension to fact (single direction), and
* `year` is a whole number in every table.
