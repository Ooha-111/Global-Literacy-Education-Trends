"""Generates (and optionally executes) Global_Literacy_Analysis.ipynb.

    python notebooks/build_notebook.py            # write notebook
    jupyter nbconvert --to notebook --execute --inplace notebooks/Global_Literacy_Analysis.ipynb
"""
from pathlib import Path

import nbformat as nbf

nb = nbf.v4.new_notebook()
cells = []
md = lambda s: cells.append(nbf.v4.new_markdown_cell(s.strip()))   # noqa: E731
code = lambda s: cells.append(nbf.v4.new_code_cell(s.strip()))     # noqa: E731

md("""
# 📊 Global Literacy & Education Trends: An Analytical Study

**Domain:** Education Analytics & Socio-Economic Data Analysis

Literacy rates are a vital measure of a country's human development, economic growth and educational outreach.
This notebook analyses **adult literacy, youth literacy, illiteracy population, GDP and years of schooling**
across countries and years to uncover **patterns, correlations and disparities** in education across the globe.

**Workflow**
1. Dataset collection (Our World in Data)
2. Data understanding
3. Data cleaning
4. Feature engineering
5. Exploratory data analysis (univariate & bivariate)
6. Data storage in SQL
7. SQL queries
8. Insights & conclusions
""")

code("""
import sys, warnings
from pathlib import Path
ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(ROOT))
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

from src import data_cleaning as dc
from src.config import FIGURES_DIR, RAW_DIR
from src.data_collection import download_all
from src.database import build_sqlite, get_connection, run_query, write_insert_script
from src.queries import QUERIES

sns.set_theme(style="whitegrid", palette="Set2")
plt.rcParams.update({"figure.dpi": 110, "figure.figsize": (11, 5)})
pd.set_option("display.max_columns", 30, "display.width", 160)
FIGURES_DIR.mkdir(parents=True, exist_ok=True)
REGION_ORDER = ["Africa", "Asia", "Europe", "North America", "South America", "Oceania"]

def save(fig, name):
    fig.savefig(FIGURES_DIR / f"{name}.png", bbox_inches="tight")
""")

md("""
## 1️⃣ Dataset collection 📥
CSV datasets from **Our World in Data** (`https://ourworldindata.org/grapher/`).
A population-by-age dataset (UN WPP via OWID) is also collected so that the illiteracy *rate* (people aged 15+)
can be turned into an absolute number of illiterate adults.

> **Note:** OWID URLs may be blocked in some local IDEs/networks — run this cell in **Google Colab** if
> downloads fail. A snapshot of the raw files is committed in `data/raw/`, so the cell skips files that exist.
""")
code("""
download_all(force=False)
sorted(p.name for p in RAW_DIR.glob("*.csv"))
""")

md("## 2️⃣ Data understanding 🔍\nLoad every raw dataset and look at its shape, columns, coverage and missing values.")
code("""
raw = {name: dc.load_raw(name) for name in
       ["adult_literacy", "youth_literacy", "illiteracy_population", "gdp_per_capita", "literacy_vs_schooling"]}
summary = pd.DataFrame({
    name: {"rows": len(d), "cols": d.shape[1], "entities": d["country"].nunique(),
           "year_min": d["year"].min(), "year_max": d["year"].max(),
           "missing_cells_%": round(d.isna().mean().mean() * 100, 1),
           "duplicates": d.duplicated(["country", "year"]).sum()}
    for name, d in raw.items()}).T
summary
""")
code("""
for name, d in raw.items():
    print(f"── {name} ──")
    print(d.dtypes.to_string(), "\\n")
raw["youth_literacy"].head()
""")
code("""
# Aggregates (regions, income groups, World) are mixed in with countries
agg = raw["illiteracy_population"].loc[~dc.is_country(raw["illiteracy_population"]["iso_code"]), "country"].unique()
print(len(agg), "non-country entities, e.g.:", list(agg[:10]))
""")
md("""
Observations:
* All files share the keys **country / iso_code / year** → we merge on `iso_code + year`.
* Literacy data is **survey based and irregular** (not every country every year); schooling is published
  only every **5 years**; GDP is annual from 1990.
* Files contain regional / income-group aggregates which must be removed for country analysis.
""")

md("""
## 3️⃣ Data cleaning 🧹
Steps implemented in `src/data_cleaning.py`:

| Step | What we do |
|---|---|
| Rename columns | Long OWID short-names → `adult_literacy_rate`, `youth_literacy_male`, `gdp_per_capita`, … |
| Standardise country names | strip whitespace + harmonise variants (e.g. *Czechia → Czech Republic*) |
| Drop aggregates | keep only ISO-3 coded countries (+ Kosovo) |
| Filter years | **1990 → last year in the data** |
| Remove duplicates | one row per `iso_code + year` |
| Unusual values | rates outside 0–100 set to NaN; check for outliers |
| Missing values | drop rows with no indicator at all; fill literacy from `100 − illiteracy`; interpolate schooling **between** 5-year benchmarks only (flagged) – no extrapolation |
| Regions | fill continent (OWID region) for every row from a combined lookup |
""")
code("""
frames = dc.build_all(save=True)
df_literacy      = frames["literacy_rates"]
df_illiteracy    = frames["illiteracy_population"]
df_gdp_schooling = frames["gdp_schooling"]
""")
code("""
for name, d in frames.items():
    print(f"── {name}: {d.shape}, duplicates on key = {d.duplicated(['iso_code','year']).sum()}")
    print((d.isna().mean() * 100).round(1).to_string(), "\\n")
""")
code("""
# Unusual values check
checks = {
    "literacy rates outside 0-100": int(((df_literacy[["adult_literacy_rate","youth_literacy_male","youth_literacy_female"]] < 0) |
                                         (df_literacy[["adult_literacy_rate","youth_literacy_male","youth_literacy_female"]] > 100)).sum().sum()),
    "negative GDP": int((df_gdp_schooling["gdp_per_capita"] <= 0).sum()),
    "schooling > 16 years": int((df_gdp_schooling["avg_years_schooling"] > 16).sum()),
    "illiteracy + literacy != 100": int(((df_illiteracy["illiteracy_rate"] + df_illiteracy["literacy_rate"] - 100).abs() > 0.5).sum()),
    "unknown region rows": int(sum((f["region"] == "Unknown").sum() for f in frames.values())),
}
pd.Series(checks, name="count")
""")
code("df_gdp_schooling.describe().T.round(2)")

md("""
## 4️⃣ Feature engineering ⚙️

| Feature | Table | Definition | Purpose |
|---|---|---|---|
| **Illiteracy %** | illiteracy_population | `illiteracy_rate` (= 100 − literacy) | share of population that is illiterate |
| **Illiterate / literate population** | illiteracy_population | rate × population aged 15+ | absolute head-count |
| **Literacy Gender Gap** | literacy_rates | youth male − youth female (pp) | gender disparity |
| **Youth Literacy Average** | literacy_rates | mean(male, female youth literacy) | single youth indicator |
| **Adult–Youth Gap** | literacy_rates | youth avg − adult literacy | generational progress |
| **Literacy Growth Rate** | literacy_rates | Δ adult literacy / Δ years since previous survey (pp/yr) | year-over-year improvement |
| **GDP per Schooling Year** | gdp_schooling | GDP per capita / avg years of schooling | economic output per year of education |
| **Education Index** | gdp_schooling | 0.5 × literacy/100 + 0.5 × min(schooling/15, 1) | access (literacy) + duration (schooling) |
| **GDP Growth Rate** | gdp_schooling | % change of GDP per capita vs previous year | economic momentum |
""")
code("""
df_literacy[["youth_literacy_avg","literacy_gender_gap","adult_youth_gap","literacy_growth_rate"]].describe().round(2)
""")
code("""
df_gdp_schooling[["gdp_per_schooling_year","education_index","gdp_growth_rate"]].describe().round(2)
""")

md("## 5️⃣ Exploratory Data Analysis 📊\n### 5.1 Univariate analysis")
code("""
def latest(df, col):
    return df.dropna(subset=[col]).sort_values("year").groupby("iso_code").tail(1)

lat_lit = latest(df_literacy, "adult_literacy_rate")
fig, ax = plt.subplots(1, 2, figsize=(14, 5))
sns.histplot(lat_lit["adult_literacy_rate"], bins=25, kde=True, ax=ax[0], color="#2E86AB")
ax[0].set_title("Adult literacy rate – latest observation per country"); ax[0].set_xlabel("%")
sns.boxplot(data=lat_lit, x="region", y="adult_literacy_rate", order=REGION_ORDER, ax=ax[1])
ax[1].set_title("Adult literacy by region"); ax[1].tick_params(axis="x", rotation=30)
save(fig, "01_adult_literacy_distribution"); plt.show()
print(lat_lit["adult_literacy_rate"].describe().round(2))
""")
code("""
g20 = df_gdp_schooling[df_gdp_schooling["year"] == 2020]
fig, ax = plt.subplots(1, 3, figsize=(16, 4.5))
sns.histplot(g20["gdp_per_capita"], bins=40, ax=ax[0], color="#3BB273"); ax[0].set_title("GDP per capita 2020 (skewed)")
sns.histplot(np.log10(g20["gdp_per_capita"].dropna()), bins=30, ax=ax[1], color="#3BB273"); ax[1].set_title("log10 GDP per capita 2020")
sns.histplot(g20["avg_years_schooling"], bins=25, ax=ax[2], color="#F3A712"); ax[2].set_title("Avg years of schooling 2020")
save(fig, "02_gdp_schooling_distribution"); plt.show()
print("GDP skewness:", round(g20["gdp_per_capita"].skew(), 2), "| log-GDP skewness:", round(np.log10(g20["gdp_per_capita"].dropna()).skew(), 2))
""")
code("""
lat_y = latest(df_literacy, "youth_literacy_female")
fig, ax = plt.subplots(figsize=(11, 4.5))
sns.kdeplot(lat_y["youth_literacy_male"], fill=True, label="Male 15-24", ax=ax)
sns.kdeplot(lat_y["youth_literacy_female"], fill=True, label="Female 15-24", ax=ax)
ax.set_xlim(0, 105); ax.set_title("Youth literacy distribution by gender (latest)"); ax.legend()
save(fig, "03_youth_literacy_gender_kde"); plt.show()
""")
code("""
# Outliers (IQR rule) in adult literacy
q1, q3 = lat_lit["adult_literacy_rate"].quantile([.25, .75]); low = q1 - 1.5 * (q3 - q1)
print(f"IQR lower fence = {low:.1f}%")
lat_lit.loc[lat_lit["adult_literacy_rate"] < low, ["country","region","year","adult_literacy_rate"]].sort_values("adult_literacy_rate")
""")

md("### 5.2 Long-term trend: literate vs illiterate world population")
code("""
world = raw["illiteracy_population"].query("country == 'World'")
fig, ax = plt.subplots(figsize=(12, 4.5))
ax.stackplot(world["year"], world["literacy_rate"], world["illiteracy_rate"],
             labels=["Literate", "Illiterate"], colors=["#2E86AB", "#E4572E"], alpha=.85)
ax.set_xlim(1800, world["year"].max()); ax.set_ylim(0, 100); ax.set_ylabel("% of population 15+")
ax.set_title("World literacy 1800 – today"); ax.legend(loc="upper left")
save(fig, "04_world_literacy_long_run"); plt.show()
world[world["year"].isin([1820, 1900, 1950, 1980, 2000, 2010, 2020, world["year"].max()])][["year","literacy_rate","illiteracy_rate"]]
""")
code("""
# Fastest improvers vs stagnation (countries with >= 15 years between first and last observation since 1990)
d = df_illiteracy.dropna(subset=["literacy_rate"]).sort_values("year")
span = d.groupby("country").agg(first_year=("year","first"), last_year=("year","last"),
                                first=("literacy_rate","first"), last=("literacy_rate","last"))
span = span[span["last_year"] - span["first_year"] >= 15]
span["pp_per_year"] = (span["last"] - span["first"]) / (span["last_year"] - span["first_year"])
span = span[span["first"] < 95]   # ignore countries already near 100%
fig, ax = plt.subplots(1, 2, figsize=(15, 5))
span.nlargest(10, "pp_per_year")["pp_per_year"].sort_values().plot.barh(ax=ax[0], color="#3BB273", title="Fastest literacy improvement (pp/yr)")
span.nsmallest(10, "pp_per_year")["pp_per_year"].sort_values().plot.barh(ax=ax[1], color="#E4572E", title="Slowest / stagnating (pp/yr)")
save(fig, "05_improvers_vs_stagnation"); plt.tight_layout(); plt.show()
""")

md("### 5.3 Bivariate analysis – literacy vs economic indicators")
code("""
d = df_gdp_schooling.dropna(subset=["literacy_rate","gdp_per_capita"]).sort_values("year").groupby("iso_code").tail(1)
d = d.assign(log_gdp=np.log10(d["gdp_per_capita"]))
fig, ax = plt.subplots(figsize=(12, 6))
sns.scatterplot(data=d, x="gdp_per_capita", y="literacy_rate", hue="region", hue_order=REGION_ORDER,
                size="population", sizes=(20, 900), alpha=.75, ax=ax, legend="brief")
k, b = np.polyfit(d["log_gdp"], d["literacy_rate"], 1)
xs = np.linspace(d["log_gdp"].min(), d["log_gdp"].max(), 100)
ax.plot(10 ** xs, np.clip(k * xs + b, 0, 100), "k--", lw=1, label="log-linear trend")
ax.set_xscale("log"); ax.set_ylim(20, 103); ax.set_title("Literacy vs GDP per capita (latest observation)"); ax.legend(bbox_to_anchor=(1.01, 1), loc="upper left")
for _, r in d.nlargest(4, "population").iterrows():
    ax.annotate(r["country"], (r["gdp_per_capita"], r["literacy_rate"]), fontsize=8)
save(fig, "06_literacy_vs_gdp"); plt.show()
r_log = d[["log_gdp","literacy_rate"]].corr().iloc[0,1]
print(f"Pearson r (log GDP, literacy) = {r_log:.2f}  |  Spearman = {d['gdp_per_capita'].corr(d['literacy_rate'], method='spearman'):.2f}")
""")
code("""
# Outliers: residuals from the log-linear fit
coef = np.polyfit(d["log_gdp"], d["literacy_rate"], 1)
d["residual"] = d["literacy_rate"] - np.polyval(coef, d["log_gdp"])
print("High literacy for their income:"); display(d.nlargest(6, "residual")[["country","year","gdp_per_capita","literacy_rate","residual"]].round(1))
print("Low literacy for their income:");  display(d.nsmallest(6, "residual")[["country","year","gdp_per_capita","literacy_rate","residual"]].round(1))
""")

md("### 5.4 Schooling years vs literacy levels")
code("""
bench = df_gdp_schooling[~df_gdp_schooling["schooling_interpolated"].astype(bool)].dropna(subset=["avg_years_schooling","literacy_rate"])
fig, ax = plt.subplots(figsize=(11, 5.5))
sns.scatterplot(data=bench, x="avg_years_schooling", y="literacy_rate", hue="region", hue_order=REGION_ORDER, alpha=.7, ax=ax)
ax.set_title("Average years of schooling vs literacy (benchmark years 1990-2020)")
save(fig, "07_schooling_vs_literacy"); plt.show()
print("Correlation:", round(bench["avg_years_schooling"].corr(bench["literacy_rate"]), 2))
bench[(bench["avg_years_schooling"] >= 7) & (bench["literacy_rate"] < 85)][["country","year","avg_years_schooling","literacy_rate"]]
""")
code("""
fig, ax = plt.subplots(figsize=(11, 4.5))
sch = df_gdp_schooling[~df_gdp_schooling["schooling_interpolated"].astype(bool)].dropna(subset=["avg_years_schooling"])
sns.lineplot(data=sch, x="year", y="avg_years_schooling", hue="region", hue_order=REGION_ORDER, marker="o", errorbar=None, ax=ax)
ax.set_title("Average years of schooling by region over time")
save(fig, "08_schooling_trend_region"); plt.show()
""")

md("### 5.5 Gender disparities & adult vs youth gap")
code("""
gg = df_literacy.dropna(subset=["literacy_gender_gap"]).assign(period=lambda x: (x["year"] // 5) * 5)
fig, ax = plt.subplots(1, 2, figsize=(16, 5.5), layout="constrained")
sns.lineplot(data=gg, x="period", y="literacy_gender_gap", hue="region", hue_order=REGION_ORDER, marker="o", errorbar=None, ax=ax[0])
ax[0].axhline(0, color="grey", lw=.8); ax[0].set_title("Youth gender gap (male − female, pp) – 5-yr averages")
ax[0].set_ylabel("gap (pp)"); ax[0].legend(fontsize=8, ncol=2, loc="lower left")
top_gap = latest(df_literacy, "literacy_gender_gap").nlargest(12, "literacy_gender_gap").set_index("country")
top_gap.sort_values("literacy_gender_gap")[["youth_literacy_male","youth_literacy_female"]].plot.barh(
    ax=ax[1], color=["#2E86AB","#E4572E"])
ax[1].set_ylabel(""); ax[1].set_xlabel("youth literacy %"); ax[1].legend(["Male 15-24", "Female 15-24"], loc="lower right", fontsize=8)
ax[1].set_title("12 widest youth gender gaps (latest observation)")
save(fig, "09_gender_gap"); plt.show()
""")
code("""
ay = latest(df_literacy, "adult_youth_gap")
fig, ax = plt.subplots(figsize=(8, 7))
sns.scatterplot(data=ay, x="adult_literacy_rate", y="youth_literacy_avg", hue="region", hue_order=REGION_ORDER, ax=ax)
ax.plot([0, 100], [0, 100], "--", color="grey"); ax.set_title("Youth vs adult literacy (above line = generational progress)")
save(fig, "10_adult_vs_youth"); plt.show()
ay.nlargest(8, "adult_youth_gap")[["country","year","adult_literacy_rate","youth_literacy_avg","adult_youth_gap"]]
""")

md("### 5.6 Rankings, regional patterns & correlation heatmap")
code("""
rk = latest(df_literacy, "adult_literacy_rate")[["country","adult_literacy_rate","youth_literacy_avg"]].merge(
     latest(df_illiteracy, "illiteracy_rate")[["country","illiteracy_rate"]], on="country", how="left").set_index("country")
both = pd.concat([rk.nlargest(10, "adult_literacy_rate"), rk.nsmallest(10, "adult_literacy_rate")])
fig, ax = plt.subplots(figsize=(8, 9))
sns.heatmap(both, annot=True, fmt=".1f", cmap="RdYlGn", ax=ax, cbar_kws={"label": "%"})
ax.set_title("Top-10 & bottom-10 performers (latest)")
save(fig, "11_rank_heatmap"); plt.show()
""")
code("""
reg = (df_illiteracy.dropna(subset=["literacy_rate"]).assign(decade=lambda x: (x["year"] // 10) * 10)
       .groupby(["region","decade"])["literacy_rate"].mean().unstack().reindex(REGION_ORDER))
fig, ax = plt.subplots(figsize=(9, 4))
sns.heatmap(reg, annot=True, fmt=".0f", cmap="YlGnBu", ax=ax); ax.set_title("Average literacy % by region and decade (countries reporting)")
save(fig, "12_region_decade_heatmap"); plt.show()
""")
code("""
m = df_gdp_schooling.merge(df_literacy, on=["country","iso_code","year","region"], how="left")
cols = ["gdp_per_capita","avg_years_schooling","literacy_rate","education_index","adult_literacy_rate",
        "youth_literacy_avg","literacy_gender_gap","gdp_per_schooling_year"]
fig, ax = plt.subplots(figsize=(9, 7))
sns.heatmap(m[cols].corr(), annot=True, fmt=".2f", cmap="RdBu_r", vmin=-1, vmax=1, ax=ax)
ax.set_title("Correlation matrix"); save(fig, "13_correlation_heatmap"); plt.show()
""")

md("### 5.7 Illiteracy and population size")
code("""
il = latest(df_illiteracy, "illiterate_population")
fig, ax = plt.subplots(figsize=(11, 6))
sns.scatterplot(data=il, x="illiteracy_rate", y="illiterate_population", hue="region", hue_order=REGION_ORDER,
                size="population", sizes=(20, 1200), alpha=.7, ax=ax, legend=False)
ax.set_yscale("log"); ax.set_title("Illiteracy % vs number of illiterate people (latest)")
for _, r in il.nlargest(8, "illiterate_population").iterrows():
    ax.annotate(r["country"], (r["illiteracy_rate"], r["illiterate_population"]), fontsize=8)
save(fig, "14_illiteracy_vs_population"); plt.show()
print("Low share but huge numbers (illiteracy < 15% and > 5M people):")
il[(il["illiteracy_rate"] < 15) & (il["illiterate_population"] > 5e6)][["country","year","illiteracy_rate","illiterate_population"]]
""")

md("### 5.8 Long-term literacy projections (simple linear trend)")
code("""
proj_countries = ["India", "Pakistan", "Nigeria", "Bangladesh", "Egypt", "Ethiopia"]
fig, ax = plt.subplots(figsize=(12, 5.5)); rows = []
for i, c in enumerate(proj_countries):
    h = df_illiteracy[df_illiteracy["country"] == c].dropna(subset=["literacy_rate"])
    if len(h) < 3: continue
    k, b = np.polyfit(h["year"], h["literacy_rate"], 1)
    fut = np.arange(h["year"].max(), 2045)
    col = sns.color_palette("Set2")[i]
    ax.plot(h["year"], h["literacy_rate"], "o-", color=col, label=c)
    ax.plot(fut, np.clip(k * fut + b, 0, 100), "--", color=col)
    rows.append({"country": c, "trend_pp_per_year": round(k, 2), "2030": round(min(k*2030+b, 100), 1),
                 "2040": round(min(k*2040+b, 100), 1)})
ax.set_title("Literacy projections to 2045 (dashed = linear trend)"); ax.set_ylabel("Literacy %"); ax.legend()
save(fig, "15_projections"); plt.show()
pd.DataFrame(rows)
""")

md("### 5.9 Impact of conflict or crises")
code("""
# Did literacy slow down or reverse? Look at negative growth between surveys and GDP shocks.
neg = df_literacy[df_literacy["literacy_growth_rate"] < -0.5][["country","year","adult_literacy_rate","literacy_growth_rate"]]
print("Survey-to-survey declines in adult literacy (> 0.5 pp/yr):"); display(neg.sort_values("literacy_growth_rate").head(10))

crisis = ["Afghanistan", "Syria", "Iraq", "Venezuela", "Yemen"]
fig, ax = plt.subplots(1, 2, figsize=(15, 5))
for c in crisis:
    h = df_illiteracy[df_illiteracy["country"] == c].dropna(subset=["literacy_rate"])
    g = df_gdp_schooling[df_gdp_schooling["country"] == c].dropna(subset=["gdp_per_capita"])
    if len(h): ax[0].plot(h["year"], h["literacy_rate"], "o-", label=c)
    if len(g): ax[1].plot(g["year"], g["gdp_per_capita"], label=c)
ax[0].set_title("Literacy in conflict-affected countries"); ax[0].legend()
ax[1].set_title("GDP per capita in conflict-affected countries"); ax[1].set_yscale("log"); ax[1].legend()
save(fig, "16_conflict_crises"); plt.show()
""")

md("## 6️⃣ Data storage in SQL 🗄️\nThree tables – `literacy_rates`, `illiteracy_population`, `gdp_schooling` – are created from "
   "`sql/create_tables.sql` (portable MySQL/SQLite DDL). Data is loaded into SQLite (`data/literacy.db`) and a MySQL-ready "
   "`sql/insert_data.sql` is generated. Use `python src/database.py --mysql` to load MySQL directly.")
code("""
build_sqlite(); write_insert_script()
conn = get_connection()
pd.DataFrame({t: [conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]] for t in
              ["literacy_rates","illiteracy_population","gdp_schooling"]}, index=["rows"])
""")

md("## 7️⃣ SQL queries 🧮")
for i, _ in enumerate(range(13)):
    code(f"""
q = QUERIES[{i}]
print(q.label); print(q.sql)
run_query(q.sql, conn)
""")

code("""
# Visualise a few query outputs
fig, ax = plt.subplots(1, 3, figsize=(18, 5))
r5 = run_query(QUERIES[4].sql, conn)
ax[0].plot(r5["year"], r5["illiteracy_rate"], "o-", color="#E4572E"); ax[0].set_title("Q5 – India illiteracy % (2000-2020)")
r6 = run_query(QUERIES[5].sql, conn)
sns.barplot(data=r6, y="country", x="illiterate_population", ax=ax[1], color="#2E86AB"); ax[1].set_title("Q6 – largest illiterate populations")
r9 = run_query(QUERIES[8].sql, conn)
ax[2].plot(r9["year"], r9["global_avg_schooling"], "o-", color="#3BB273"); ax[2].set_title("Q9 – global avg schooling years")
save(fig, "17_sql_query_outputs"); plt.tight_layout(); plt.show()
""")

md("""## 8️⃣ Key insights 💡
See also `reports/insights.md`.

1. **World literacy rose from 12% (1820) to 36% (1950) to 87.7% (2024)**, but progress since 2000 has slowed (+7 pp).
2. **Africa lags**: average adult literacy is 68.7% vs 98.3% in Europe. Lowest: South Sudan, Chad, Niger, Mali, Afghanistan.
3. **Absolute numbers matter**: India has ~197 M illiterate adults; China has ~38 M even though only 3.3% are illiterate.
4. **Literacy and income are linked** (r = 0.69 with log GDP), but Tajikistan, Kiribati and Kyrgyzstan beat their income level while Chad, Mali and Guinea fall far below it.
5. **Schooling is the stronger driver** (r = 0.76); global average schooling rose from 6.7 to 9.4 years (1990→2020). Yet India, Bangladesh, Egypt and Ghana have 7+ years of schooling with literacy < 85%, which points to an education-quality gap.
6. **The gender gap is closing**: in Asia it fell from 7.5 pp to 1.1 pp and in Africa from 12.4 pp to 3.8 pp. Afghanistan, Chad and CAR still show gaps of 20 to 40 pp.
7. **Generational progress**: youth literacy far exceeds adult literacy in Bhutan, Sierra Leone, Nepal, Morocco and Ethiopia.
8. **Projections**: Bangladesh, Egypt and India are on track for at least 94% by 2040. Pakistan (~72%) and Nigeria (~72%) are not.""")

nb["cells"] = cells
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
out = Path(__file__).with_name("Global_Literacy_Analysis.ipynb")
nbf.write(nb, out)
print("wrote", out)
