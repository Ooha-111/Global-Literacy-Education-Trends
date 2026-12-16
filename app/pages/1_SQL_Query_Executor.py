import plotly.express as px
import streamlit as st

from utils import QUERIES, TABLES, connection, is_read_only, page_header, run_sql

page_header("🧮 SQL Query Executor", "Run the project queries or write your own read-only SQL (SQLite dialect).")

with st.sidebar:
    st.header("Schema")
    conn = connection()
    for t in TABLES:
        cols = [r[1] for r in conn.execute(f"PRAGMA table_info({t})")]
        with st.expander(t):
            st.code("\n".join(cols), language="text")

sections = ["All"] + sorted({q.section for q in QUERIES}, key=lambda s: [q.section for q in QUERIES].index(s))
section = st.radio("Query group", sections, horizontal=True)
options = [q for q in QUERIES if section == "All" or q.section == section]
labels = [q.label for q in options] + ["✏️ Custom query"]
choice = st.selectbox("Choose a query", labels)

default_sql = next((q.sql for q in options if q.label == choice),
                   "SELECT country, year, adult_literacy_rate\nFROM literacy_rates\nWHERE year = 2020\nORDER BY adult_literacy_rate DESC\nLIMIT 20;")
sql = st.text_area("SQL", value=default_sql, height=230, key=f"sql_{choice}")

if st.button("▶ Run query", type="primary") or choice != "✏️ Custom query":
    if not is_read_only(sql):
        st.error("Only a single SELECT / WITH statement is allowed.")
        st.stop()
    try:
        df = run_sql(sql)
    except Exception as exc:  # show SQL errors to the user
        st.error(f"SQL error: {exc}")
        st.stop()

    st.success(f"{len(df)} rows returned")
    st.dataframe(df, width="stretch", hide_index=True)
    st.download_button("Download CSV", df.to_csv(index=False), "query_result.csv", "text/csv")

    numeric = df.select_dtypes("number").columns.tolist()
    if len(df) and numeric:
        st.subheader("Chart")
        c1, c2, c3 = st.columns(3)
        x_default = "year" if "year" in df and df["year"].nunique() > 1 else (
            "country" if "country" in df else df.columns[0])
        x = c1.selectbox("X axis", df.columns.tolist(), index=df.columns.tolist().index(x_default))
        y_opts = [c for c in numeric if c != x] or numeric
        y = c2.selectbox("Y axis", y_opts)
        kind = c3.selectbox("Chart type", ["bar", "line", "scatter"],
                            index=1 if x == "year" else 0)
        color = "region" if "region" in df and x != "region" else None
        plot = {"bar": px.bar, "line": px.line, "scatter": px.scatter}[kind]
        fig = plot(df, x=x, y=y, color=color, hover_name="country" if "country" in df else None)
        st.plotly_chart(fig, width="stretch")
