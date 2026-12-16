import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils import REGION_COLORS, load_table, page_header

page_header("📈 EDA Visualizations", "Univariate and bivariate analysis of literacy, illiteracy, GDP and schooling.")

lit = load_table("literacy_rates")
ill = load_table("illiteracy_population")
gdp = load_table("gdp_schooling")
bench = gdp[(gdp["schooling_interpolated"] == False) & gdp["avg_years_schooling"].notna()]  # noqa: E712

regions = sorted(gdp["region"].dropna().unique())
sel_regions = st.sidebar.multiselect("Regions", regions, default=regions)
lit, ill, gdp, bench = (d[d["region"].isin(sel_regions)] for d in (lit, ill, gdp, bench))


def latest(df: pd.DataFrame, col: str) -> pd.DataFrame:
    return df.dropna(subset=[col]).sort_values("year").groupby("iso_code").tail(1)


tabs = st.tabs(["Univariate", "Literacy vs GDP", "Schooling vs Literacy", "Gender gap",
                "Adult vs Youth", "Rankings", "Illiteracy & population", "Correlations", "Projections"])

# ---------------- Univariate ----------------
with tabs[0]:
    c1, c2 = st.columns(2)
    d = latest(lit, "adult_literacy_rate")
    c1.plotly_chart(px.histogram(d, x="adult_literacy_rate", nbins=25, color="region",
                                 color_discrete_map=REGION_COLORS, title="Adult literacy % (latest per country)"),
                    width="stretch")
    c2.plotly_chart(px.box(d, x="region", y="adult_literacy_rate", color="region", points="all",
                           color_discrete_map=REGION_COLORS, hover_name="country",
                           title="Adult literacy by region"), width="stretch")
    c3, c4 = st.columns(2)
    g20 = gdp[gdp["year"] == 2020].dropna(subset=["gdp_per_capita"])
    c3.plotly_chart(px.histogram(g20, x="gdp_per_capita", nbins=40, log_y=False,
                                 title="GDP per capita, 2020 (right-skewed)"), width="stretch")
    b20 = bench[bench["year"] == 2020]
    c4.plotly_chart(px.histogram(b20, x="avg_years_schooling", nbins=25,
                                 title="Average years of schooling, 2020"), width="stretch")

# ---------------- Literacy vs GDP ----------------
with tabs[1]:
    d = gdp.dropna(subset=["literacy_rate", "gdp_per_capita"])
    d = d.sort_values("year").groupby("iso_code").tail(1)
    fig = px.scatter(d, x="gdp_per_capita", y="literacy_rate", color="region", hover_name="country",
                     log_x=True, trendline="ols", trendline_scope="overall",
                     color_discrete_map=REGION_COLORS,
                     labels={"gdp_per_capita": "GDP per capita (PPP, log scale)", "literacy_rate": "Literacy %"},
                     title="Latest literacy vs GDP per capita")
    st.plotly_chart(fig, width="stretch")
    r = np.corrcoef(np.log10(d["gdp_per_capita"]), d["literacy_rate"])[0, 1]
    st.info(f"Correlation between log(GDP per capita) and literacy: **r = {r:.2f}**. "
            "Outliers below the trend line have low literacy for their income; those above are 'over-achievers'.")
    d = d.assign(resid=d["literacy_rate"] - np.poly1d(np.polyfit(np.log10(d["gdp_per_capita"]), d["literacy_rate"], 1))(np.log10(d["gdp_per_capita"])))
    c1, c2 = st.columns(2)
    c1.write("**High literacy, low GDP (over-achievers)**")
    c1.dataframe(d.nlargest(8, "resid")[["country", "year", "gdp_per_capita", "literacy_rate"]], hide_index=True)
    c2.write("**Low literacy for their income**")
    c2.dataframe(d.nsmallest(8, "resid")[["country", "year", "gdp_per_capita", "literacy_rate"]], hide_index=True)

# ---------------- Schooling vs literacy ----------------
with tabs[2]:
    d = bench.dropna(subset=["literacy_rate"])
    fig = px.scatter(d, x="avg_years_schooling", y="literacy_rate", color="region", hover_name="country",
                     animation_frame="year" if d["year"].nunique() > 1 else None,
                     color_discrete_map=REGION_COLORS, range_x=[0, 15], range_y=[0, 105],
                     title="Average years of schooling vs literacy (benchmark years)")
    st.plotly_chart(fig, width="stretch")
    st.write("**Countries where schooling does not translate into high literacy** (≥ 7 years schooling, literacy < 85%)")
    st.dataframe(d[(d["avg_years_schooling"] >= 7) & (d["literacy_rate"] < 85)]
                 [["country", "year", "avg_years_schooling", "literacy_rate"]].sort_values("year"),
                 hide_index=True)

# ---------------- Gender gap ----------------
with tabs[3]:
    d = lit.dropna(subset=["literacy_gender_gap"])
    reg = d.assign(period=(d["year"] // 5) * 5).groupby(["period", "region"], as_index=False)["literacy_gender_gap"].mean()
    st.plotly_chart(px.line(reg, x="period", y="literacy_gender_gap", color="region", markers=True,
                            color_discrete_map=REGION_COLORS,
                            title="Youth literacy gender gap (male − female, pp), 5-year averages"),
                    width="stretch")
    lt = latest(lit, "literacy_gender_gap").nlargest(15, "literacy_gender_gap")
    fig = go.Figure()
    fig.add_bar(y=lt["country"], x=lt["youth_literacy_male"], name="Male", orientation="h", marker_color="#2E86AB")
    fig.add_bar(y=lt["country"], x=lt["youth_literacy_female"], name="Female", orientation="h", marker_color="#E4572E")
    fig.update_layout(barmode="group", title="15 widest youth gender gaps (latest)", height=520,
                      yaxis=dict(autorange="reversed"))
    st.plotly_chart(fig, width="stretch")

# ---------------- Adult vs youth ----------------
with tabs[4]:
    d = latest(lit, "adult_youth_gap")
    fig = px.scatter(d, x="adult_literacy_rate", y="youth_literacy_avg", color="region", hover_name="country",
                     color_discrete_map=REGION_COLORS, title="Youth vs adult literacy (points above the line = progress)")
    fig.add_shape(type="line", x0=0, y0=0, x1=100, y1=100, line=dict(dash="dash", color="grey"))
    st.plotly_chart(fig, width="stretch")
    st.dataframe(d.nlargest(10, "adult_youth_gap")[["country", "year", "adult_literacy_rate",
                                                     "youth_literacy_avg", "adult_youth_gap"]], hide_index=True)

# ---------------- Rankings ----------------
with tabs[5]:
    d = latest(lit, "adult_literacy_rate")[["country", "adult_literacy_rate", "youth_literacy_avg"]]
    i = latest(ill, "illiteracy_rate")[["country", "illiteracy_rate"]]
    d = d.merge(i, on="country", how="left").set_index("country")
    n = st.slider("Countries per side", 5, 25, 15)
    both = pd.concat([d.nlargest(n, "adult_literacy_rate"), d.nsmallest(n, "adult_literacy_rate")])
    fig = px.imshow(both, color_continuous_scale="RdYlGn", aspect="auto", text_auto=".1f",
                    title="Top & bottom performers heatmap (illiteracy column: lower is better)")
    fig.update_layout(height=40 + 24 * len(both))
    st.plotly_chart(fig, width="stretch")

# ---------------- Illiteracy & population ----------------
with tabs[6]:
    d = latest(ill, "illiterate_population")
    fig = px.scatter(d, x="illiteracy_rate", y="illiterate_population", size="population", color="region",
                     hover_name="country", log_y=True, color_discrete_map=REGION_COLORS,
                     title="Illiteracy % vs number of illiterate people (latest)")
    st.plotly_chart(fig, width="stretch")
    st.write("**Low % but huge numbers** (illiteracy < 15% but > 5 M people)")
    st.dataframe(d[(d["illiteracy_rate"] < 15) & (d["illiterate_population"] > 5e6)]
                 [["country", "year", "illiteracy_rate", "illiterate_population"]], hide_index=True)

# ---------------- Correlations ----------------
with tabs[7]:
    m = gdp.merge(lit, on=["country", "iso_code", "year", "region"], how="left")
    cols = ["gdp_per_capita", "avg_years_schooling", "literacy_rate", "education_index",
            "adult_literacy_rate", "youth_literacy_avg", "literacy_gender_gap", "gdp_per_schooling_year"]
    corr = m[cols].corr()
    st.plotly_chart(px.imshow(corr, text_auto=".2f", color_continuous_scale="RdBu_r", zmin=-1, zmax=1,
                              title="Correlation matrix"), width="stretch")

# ---------------- Projections ----------------
with tabs[8]:
    src = load_table("illiteracy_population")
    countries = sorted(src["country"].unique())
    picks = st.multiselect("Countries", countries,
                           default=[c for c in ["India", "Nigeria", "Pakistan", "Bangladesh"] if c in countries])
    horizon = st.slider("Forecast horizon (years)", 5, 20, 15)
    fig = go.Figure()
    for c in picks:
        h = src[(src["country"] == c)].dropna(subset=["literacy_rate"])
        if len(h) < 3:
            continue
        coef = np.polyfit(h["year"], h["literacy_rate"], 1)
        fut = np.arange(h["year"].max(), h["year"].max() + horizon + 1)
        fig.add_scatter(x=h["year"], y=h["literacy_rate"], mode="markers+lines", name=f"{c} (actual)")
        fig.add_scatter(x=fut, y=np.clip(np.polyval(coef, fut), 0, 100), mode="lines",
                        line=dict(dash="dash"), name=f"{c} (trend, {coef[0]:+.2f} pp/yr)")
    fig.update_layout(title="Simple linear-trend literacy projections", yaxis_title="Literacy %", height=520)
    st.plotly_chart(fig, width="stretch")
    st.caption("Linear trend fitted on 1990+ observations, capped at 100%. Indicative only.")
