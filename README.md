# 📊 Global Literacy & Education Trends: An Analytical Study

**Domain:** Education Analytics & Socio-Economic Data Analysis  
**Stack:** Python · Pandas · NumPy · Matplotlib · Seaborn · Plotly · SQL (SQLite / MySQL) · Streamlit

[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://global-literacy-education-trends-3dxtxvhtrvp3qytwgo8bai.streamlit.app/)  
**🚀 Live demo:** https://global-literacy-education-trends-3dxtxvhtrvp3qytwgo8bai.streamlit.app/

Literacy rates are a vital measure of a country's human development, economic growth and educational outreach.
This project analyses **adult literacy, youth literacy, illiterate population, GDP per capita and years of
schooling** across countries (1990 – 2024) to uncover **patterns, correlations and disparities** in education
across the globe.

![Streamlit home](reports/figures/app_home.png)

---

## 🔑 Headline findings
| | |
|---|---|
| 🌍 World literacy | 12% (1820) → 36% (1950) → **87.7% (2024)**; progress has slowed since 2000 |
| 🧮 Illiterate adults | **~686 M** in total (latest survey per country); India alone has **~197 M** |
| 💰 Literacy vs GDP | r = **0.69** (log GDP). Tajikistan and Kiribati do far better than their income predicts; Chad, Mali and Guinea do far worse |
| 🎓 Literacy vs schooling | r = **0.76**. Average schooling rose from 6.7 to 9.4 years (1990 → 2020) |
| ♀️ Gender gap (youth) | Asia went from 7.5 to 1.1 pp and Africa from 12.4 to 3.8 pp. Afghanistan, Chad and CAR still show 20–40 pp |
| 📈 Projections | India reaches about 94% by 2040. Pakistan and Nigeria reach only about 72% |

Full write-up: **[reports/insights.md](reports/insights.md)**

---

## 📁 Project structure
```
├── data/
│   ├── raw/                     # OWID CSV snapshots (6 files)
│   ├── processed/               # 3 cleaned dataframes (CSV)
│   │   ├── literacy_rates.csv
│   │   ├── illiteracy_population.csv
│   │   └── gdp_schooling.csv
│   └── literacy.db              # SQLite database with the 3 tables
├── sql/
│   ├── create_tables.sql        # table creation (MySQL 8 / SQLite)
│   ├── insert_data.sql          # data insertion script (generated)
│   └── queries.sql              # the 13 analysis queries
├── src/
│   ├── config.py                # paths, URLs, settings
│   ├── data_collection.py       # 1. download from Our World in Data
│   ├── data_cleaning.py         # 2-4. understanding, cleaning, feature engineering
│   ├── database.py              # 5. SQL storage (SQLite + optional MySQL)
│   └── queries.py               # 7. query loader used by notebook & app
├── notebooks/
│   ├── Global_Literacy_Analysis.ipynb   # EDA, SQL outputs, visualisations (executed)
│   └── build_notebook.py                # regenerates the notebook
├── app/                         # Streamlit multi-page app
│   ├── Home.py
│   └── pages/
│       ├── 1_SQL_Query_Executor.py
│       ├── 2_EDA_Visualizations.py
│       └── 3_Country_Profile.py
├── powerbi/                     # Power BI data model, DAX measures, theme, build guide
├── reports/
│   ├── insights.md              # summary of findings & recommendations
│   └── figures/                 # all charts (PNG)
├── run_pipeline.py              # one command: collect → clean → SQL → queries
└── requirements.txt
```

---

## 🚀 Quick start
```bash
git clone https://github.com/Ooha-111/Global-Literacy-Education-Trends.git
cd Global-Literacy-Education-Trends
pip install -r requirements.txt        # app + pipeline
pip install -r requirements-dev.txt    # + Jupyter & MySQL tools

python run_pipeline.py              # rebuild cleaned data, DB and print all query results
streamlit run app/Home.py           # launch the dashboard
jupyter notebook notebooks/Global_Literacy_Analysis.ipynb
```
The raw data snapshot, the cleaned CSVs and the SQLite DB are committed, so the app and the notebook work
straight away. Run `python run_pipeline.py --download` to pull fresh data from OWID.

> **Note:** OWID URLs can be blocked on some local networks. If downloading fails, run
> `src/data_collection.py` (or the first notebook cells) in **Google Colab** and copy the CSVs into `data/raw/`.

### Using MySQL instead of SQLite
```bash
pip install sqlalchemy pymysql
mysql -u root -p -e "CREATE DATABASE literacy_db"
export MYSQL_URL="mysql+pymysql://root:<password>@localhost:3306/literacy_db"
python src/database.py --mysql
# or: mysql -u root -p literacy_db < sql/create_tables.sql && mysql -u root -p literacy_db < sql/insert_data.sql
```
All queries in `sql/queries.sql` are portable between MySQL 8+ and SQLite 3.25+.

---

## 🔄 Workflow

### 1️⃣ Dataset collection
| Indicator | OWID grapher dataset |
|---|---|
| Adult literacy rate | `literacy-rate-adults` |
| Youth literacy rate (male, female) | `literacy-rate-of-young-men-and-women` |
| Literate / illiterate population | `literate-and-illiterate-world-population` |
| GDP per capita | `gdp-per-capita-worldbank` |
| Average years of schooling | `literacy-rates-vs-average-years-of-schooling` |
| Population by age *(extra, for head-counts)* | `population-young-working-elderly` |

### 2️⃣ Data understanding
The datasets are loaded into DataFrames and merged on `iso_code + year` into three tables:
`df_literacy` (adult & youth literacy), `df_illiteracy` (illiterate population), `df_gdp_schooling` (GDP & schooling).

### 3️⃣ Data cleaning
* Renamed OWID's long column names (for example `adult_literacy_rate` and `gdp_per_capita`).
* Standardised country names and dropped regional and income-group aggregates.
* Filtered the data to **1990 → the last year available** (2024).
* Removed duplicates (one row per country-year).
* Set rates outside 0–100 to missing.
* Missing values:
  * Dropped rows that have no indicator at all.
  * Filled literacy as `100 − illiteracy` where only one of the two was present.
  * Interpolated schooling linearly **only between** its 5-year benchmark years (marked in `schooling_interpolated`). It is never extrapolated.

### 4️⃣ Feature engineering
| Feature | Definition |
|---|---|
| Illiteracy % | `illiteracy_rate` (share of population 15+) |
| Illiterate / literate population | rate × population aged 15+ |
| Literacy Gender Gap | youth male − youth female literacy (pp) |
| Youth Literacy Average | mean of male & female youth literacy |
| Adult–Youth Gap | youth average − adult literacy |
| Literacy Growth Rate | Δ adult literacy / Δ years since previous survey (pp per year) |
| GDP per Schooling Year | GDP per capita ÷ average years of schooling |
| Education Index | 0.5 × literacy/100 + 0.5 × min(schooling/15, 1) |
| GDP Growth Rate | year-over-year % change in GDP per capita |

### 5️⃣ EDA (notebook)
* **Univariate:** distributions, box plots by region and outliers (IQR rule).
* **Bivariate:**
  * Literacy vs GDP, with residual-based outliers.
  * Schooling vs literacy.
  * Correlation heatmap.
* **Trends and comparisons:**
  * The world's literacy trend from 1820.
  * Fastest-improving vs stagnating countries.
  * The gender gap over time.
  * Adult vs youth literacy.
  * Rankings heatmap.
  * Regional patterns by decade.
  * Illiteracy vs population size.
* **Projections and crises:** linear-trend projections to 2045, and the impact of conflicts and crises.

### 6️⃣ SQL storage
Three tables: `literacy_rates`, `illiteracy_population`, `gdp_schooling`. See `sql/create_tables.sql`.

### 7️⃣ SQL queries (`sql/queries.sql`)
| # | Table | Question |
|---|---|---|
| 1 | literacy_rates | Top 5 countries with highest adult literacy in 2020 |
| 2 | literacy_rates | Countries where female youth literacy < 80% |
| 3 | literacy_rates | Average adult literacy per continent |
| 4 | illiteracy_population | Countries with illiteracy % > 20% in 2000 |
| 5 | illiteracy_population | Trend of illiteracy % for India (2000–2020) |
| 6 | illiteracy_population | Top 10 countries with the largest illiterate population (latest year) |
| 7 | gdp_schooling | Countries with avg schooling > 7 and GDP per capita < 5000 |
| 8 | gdp_schooling | Rank countries by GDP per schooling year (2020) |
| 9 | gdp_schooling | Global average schooling years per year |
| 10 | join | Top 10 countries (2020) with the highest GDP but < 6 years of schooling |
| 11 | join | High illiterate population despite > 10 years of schooling |
| 12 | join | Literacy vs GDP per capita growth for India over the last 20 years |
| 13 | join | Youth male vs female literacy gap for countries with GDP > $30,000 (2020) |

---

## 📊 Power BI dashboard
The [`powerbi/`](powerbi/) folder holds a ready-to-import data model and a step-by-step build guide.

The data model is a star schema with:
* `dim_country` and `dim_year`;
* 3 fact tables;
* a projection table;
* the 13 SQL query outputs.

The folder also has 30 DAX measures and a colour theme.

The guide ([powerbi/POWERBI_GUIDE.md](powerbi/POWERBI_GUIDE.md)) covers a 5-page dashboard. The pages are Overview; Literacy, Gender & Generations; Economy & Schooling; Illiteracy, Rankings & Outlook; and SQL Results. Together they cover all 10 visualization ideas from the project brief. Run `python src/powerbi_export.py` to regenerate the data.

---

## ☁️ Deploy on Streamlit Community Cloud
1. Sign in at <https://share.streamlit.io> with GitHub.
2. Click **Create app** and choose **Deploy a public app from GitHub**. Then fill in:
   * Repository: `Ooha-111/Global-Literacy-Education-Trends`
   * Branch: `main`
   * Main file path: `app/Home.py`
3. Click **Deploy**. Streamlit installs `requirements.txt`, and the committed SQLite DB means no extra setup is needed.

---

## 💻 Streamlit app
| Page | What it does |
|---|---|
| **Home** | KPIs, world literacy map, literacy-vs-GDP bubble chart, schooling by region |
| **SQL Query Executor** | Pick any of the 13 queries or write your own read-only `SELECT`. Shows the table, a configurable chart and a CSV download |
| **EDA Visualizations** | 9 interactive tabs (univariate, literacy vs GDP, schooling, gender gap, adult vs youth, rankings heatmap, illiteracy vs population, correlations, projections) with a region filter |
| **Country Profile** | Pick a country and a year to see every indicator (with the latest available value) and its trends over time |

| SQL Query Executor | Country Profile |
|---|---|
| ![](reports/figures/app_sql_executor.png) | ![](reports/figures/app_country_profile.png) |

---

## ⚠️ Data caveats
* Literacy data comes from irregular surveys and censuses, so not every country has data for every year.
* Schooling data is published every 5 years, and the years in between are interpolated.
* Population data runs only to 2023, so rows for 2024 have rates but no head-counts.

## 📚 Data source
Our World in Data – <https://ourworldindata.org> (UNESCO Institute for Statistics, World Bank, Lee-Lee, UN WPP).
Licensed under CC BY 4.0.

## 🏷️ Tags
`Python` `Pandas` `NumPy` `Matplotlib` `Seaborn` `Plotly` `SQL` `MySQL` `Data Cleaning` `EDA`
`Power BI` `Streamlit` `Data Visualization` `Feature Engineering` `Education Analytics` `Socio-Economic Analysis`
