"""Shared helpers for the Streamlit pages."""
import re
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import DB_PATH, PROCESSED_DIR  # noqa: E402
from src.database import build_sqlite, get_connection  # noqa: E402
from src.queries import QUERIES  # noqa: E402

TABLES = ["literacy_rates", "illiteracy_population", "gdp_schooling"]

REGION_COLORS = {
    "Africa": "#E4572E", "Asia": "#F3A712", "Europe": "#2E86AB",
    "North America": "#A23B72", "South America": "#3BB273", "Oceania": "#6C5B7B",
    "Unknown": "#9E9E9E",
}


@st.cache_resource
def connection():
    if not DB_PATH.exists():
        build_sqlite()
    return get_connection()


@st.cache_data
def load_table(name: str) -> pd.DataFrame:
    return pd.read_csv(PROCESSED_DIR / f"{name}.csv")


@st.cache_data
def run_sql(sql: str) -> pd.DataFrame:
    return pd.read_sql_query(sql, connection())


_FORBIDDEN = re.compile(r"\b(insert|update|delete|drop|alter|create|replace|attach|detach|pragma|vacuum)\b", re.I)


def is_read_only(sql: str) -> bool:
    """Allow only a single SELECT / WITH statement in the query executor."""
    body = sql.strip().rstrip(";").strip()
    if ";" in body:
        return False
    return bool(re.match(r"^(select|with)\b", body, re.I)) and not _FORBIDDEN.search(body)


def page_header(title: str, subtitle: str = "") -> None:
    st.set_page_config(page_title=title, page_icon="📚", layout="wide")
    st.title(title)
    if subtitle:
        st.caption(subtitle)
