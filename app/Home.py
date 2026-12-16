"""Streamlit entry point:  streamlit run app/Home.py"""
import plotly.express as px
import streamlit as st

from utils import REGION_COLORS, load_table, page_header

page_header("📊 Global Literacy & Education Trends",
            "An analytical study of literacy, illiteracy, GDP and schooling across countries (1990 – latest). "
            "Data: Our World in Data.")

lit = load_table("literacy_rates")
ill = load_table("illiteracy_population")
gdp = load_table("gdp_schooling")

latest_lit = lit.dropna(subset=["adult_literacy_rate"]).sort_values("year").groupby("iso_code").tail(1)
latest_ill = ill.dropna(subset=["illiterate_population"]).sort_values("year").groupby("iso_code").tail(1)
bench = gdp[(gdp["schooling_interpolated"] == False) & gdp["avg_years_schooling"].notna()]  # noqa: E712
last_bench = int(bench["year"].max())

c1, c2, c3, c4 = st.columns(4)
c1.metric("Countries covered", f"{gdp['iso_code'].nunique()}")
c2.metric("Median adult literacy (latest)", f"{latest_lit['adult_literacy_rate'].median():.1f}%")
c3.metric("Illiterate people (latest obs.)", f"{latest_ill['illiterate_population'].sum() / 1e6:,.0f} M",
          help="Sum of each country's most recent illiterate head-count; countries without data are excluded.")
c4.metric(f"Global avg schooling ({last_bench})",
          f"{bench[bench['year'] == last_bench]['avg_years_schooling'].mean():.1f} yrs")

st.subheader("Adult literacy around the world (latest observation per country)")
fig = px.choropleth(latest_lit, locations="iso_code", color="adult_literacy_rate",
                    hover_name="country", hover_data={"year": True, "iso_code": False},
                    color_continuous_scale="YlGnBu", range_color=(20, 100),
                    labels={"adult_literacy_rate": "Adult literacy %"})
fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), height=430)
st.plotly_chart(fig, width="stretch")

left, right = st.columns(2)
with left:
    st.subheader("Literacy vs GDP per capita")
    yr = int(bench["year"].max())
    d = gdp[(gdp["year"] == yr)].dropna(subset=["literacy_rate", "gdp_per_capita"])
    fig = px.scatter(d, x="gdp_per_capita", y="literacy_rate", color="region", size="population",
                     hover_name="country", log_x=True, color_discrete_map=REGION_COLORS,
                     labels={"gdp_per_capita": "GDP per capita (PPP, log)", "literacy_rate": "Literacy %"})
    st.plotly_chart(fig, width="stretch")
    st.caption(f"Year {yr}. Bubble size = population.")
with right:
    st.subheader("Average schooling by region")
    d = bench.groupby(["year", "region"], as_index=False)["avg_years_schooling"].mean()
    fig = px.line(d, x="year", y="avg_years_schooling", color="region", markers=True,
                  color_discrete_map=REGION_COLORS, labels={"avg_years_schooling": "Years of schooling"})
    st.plotly_chart(fig, width="stretch")

st.markdown("""
### Pages
- **SQL Query Executor** – run the 13 project queries or your own `SELECT`, see the table and a chart.
- **EDA Visualizations** – univariate & bivariate analysis, gender gap, rankings, projections.
- **Country Profile** – pick a country and a year to see every indicator over time.
""")
