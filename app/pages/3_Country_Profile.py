import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from utils import load_table, page_header

page_header("🌍 Country Profile", "Select a country and a year to see all indicators over time.")

lit = load_table("literacy_rates")
ill = load_table("illiteracy_population")
gdp = load_table("gdp_schooling")

countries = sorted(set(lit["country"]) | set(ill["country"]) | set(gdp["country"]))
c1, c2 = st.columns([2, 1])
country = c1.selectbox("Country", countries, index=countries.index("India") if "India" in countries else 0)

l, i, g = (d[d["country"] == country].sort_values("year") for d in (lit, ill, gdp))
years = sorted(set(l["year"]) | set(i["year"]) | set(g["year"]))
year = c2.selectbox("Year", years, index=len(years) - 1)

region = next((d["region"].iloc[0] for d in (g, l, i) if len(d)), "Unknown")
st.markdown(f"**Region:** {region}")


def value_at(df: pd.DataFrame, col: str):
    """Value for the chosen year, else the closest earlier observation."""
    d = df[(df["year"] <= year)].dropna(subset=[col])
    if d.empty:
        return None, None
    row = d.iloc[-1]
    return row[col], int(row["year"])


def metric(col, label, df, field, fmt):
    v, y = value_at(df, field)
    col.metric(label, "—" if v is None else fmt(v),
               help=None if y is None or y == year else f"Latest available: {y}")


m = st.columns(4)
metric(m[0], "Adult literacy", l, "adult_literacy_rate", lambda v: f"{v:.1f}%")
metric(m[1], "Youth literacy (avg)", l, "youth_literacy_avg", lambda v: f"{v:.1f}%")
metric(m[2], "Gender gap (M−F)", l, "literacy_gender_gap", lambda v: f"{v:+.1f} pp")
metric(m[3], "Illiteracy rate", i, "illiteracy_rate", lambda v: f"{v:.1f}%")
m = st.columns(4)
metric(m[0], "Illiterate people", i, "illiterate_population", lambda v: f"{v / 1e6:,.2f} M")
metric(m[1], "GDP per capita (PPP)", g, "gdp_per_capita", lambda v: f"${v:,.0f}")
metric(m[2], "Avg years of schooling", g, "avg_years_schooling", lambda v: f"{v:.1f}")
metric(m[3], "Education index", g, "education_index", lambda v: f"{v:.2f}")

st.divider()
left, right = st.columns(2)

with left:
    fig = go.Figure()
    for col, name in [("adult_literacy_rate", "Adult"), ("youth_literacy_male", "Youth male"),
                      ("youth_literacy_female", "Youth female")]:
        d = l.dropna(subset=[col])
        fig.add_scatter(x=d["year"], y=d[col], mode="lines+markers", name=name)
    d = i.dropna(subset=["literacy_rate"])
    fig.add_scatter(x=d["year"], y=d["literacy_rate"], mode="markers", name="Literacy (all sources)",
                    marker=dict(symbol="x", color="grey"))
    fig.add_vline(x=year, line_dash="dot")
    fig.update_layout(title="Literacy rates", yaxis_title="%", height=400)
    st.plotly_chart(fig, width="stretch")

with right:
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    d = g.dropna(subset=["gdp_per_capita"])
    fig.add_scatter(x=d["year"], y=d["gdp_per_capita"], name="GDP per capita", secondary_y=False)
    d = g.dropna(subset=["avg_years_schooling"])
    fig.add_scatter(x=d["year"], y=d["avg_years_schooling"], name="Years of schooling",
                    mode="lines+markers", secondary_y=True)
    fig.add_vline(x=year, line_dash="dot")
    fig.update_yaxes(title_text="GDP per capita ($ PPP)", secondary_y=False)
    fig.update_yaxes(title_text="Years of schooling", secondary_y=True)
    fig.update_layout(title="GDP & schooling", height=400)
    st.plotly_chart(fig, width="stretch")

d = i.dropna(subset=["illiterate_population"])
if len(d):
    fig = px.bar(d, x="year", y=["literate_population", "illiterate_population"],
                 title="Literate vs illiterate population", barmode="stack")
    st.plotly_chart(fig, width="stretch")

with st.expander("Raw data for this country"):
    st.write("literacy_rates");        st.dataframe(l, hide_index=True)
    st.write("illiteracy_population"); st.dataframe(i, hide_index=True)
    st.write("gdp_schooling");         st.dataframe(g, hide_index=True)
