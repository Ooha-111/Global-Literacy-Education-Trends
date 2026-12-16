"""Export a Power BI-ready data model to ``powerbi/data``.

Star schema (import these CSVs, or connect Power BI to the MySQL DB):

    dim_country  (iso_code PK, country, region)
    dim_year     (year PK, decade, period_5y)
    literacy_rates, illiteracy_population, gdp_schooling   -> facts (iso_code, year)
    literacy_projection                                    -> linear-trend forecast to 2040
    query_outputs/Q01..Q13_*.csv                           -> outputs of the 13 SQL queries

    python src/powerbi_export.py
"""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

if __package__ in (None, ""):
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from src.config import PROCESSED_DIR, ROOT
from src.database import get_connection, run_query
from src.queries import QUERIES

OUT = ROOT / "powerbi" / "data"
FACTS = ["literacy_rates", "illiteracy_population", "gdp_schooling"]


def build_projection(ill: pd.DataFrame, horizon: int = 2040, min_points: int = 4) -> pd.DataFrame:
    """Linear trend of literacy_rate per country (1990+), projected to ``horizon``."""
    rows = []
    for iso, g in ill.dropna(subset=["literacy_rate"]).groupby("iso_code"):
        if len(g) < min_points or g["year"].max() - g["year"].min() < 10:
            continue
        k, b = np.polyfit(g["year"], g["literacy_rate"], 1)
        for y in range(int(g["year"].max()) + 1, horizon + 1):
            rows.append({"iso_code": iso, "year": y,
                         "literacy_projected": round(float(np.clip(k * y + b, 0, 100)), 2),
                         "trend_pp_per_year": round(float(k), 3)})
    return pd.DataFrame(rows)


def export() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    facts = {n: pd.read_csv(PROCESSED_DIR / f"{n}.csv") for n in FACTS}

    countries = (pd.concat(f[["iso_code", "country", "region"]] for f in facts.values())
                 .drop_duplicates("iso_code").sort_values("country"))
    countries.to_csv(OUT / "dim_country.csv", index=False)

    proj = build_projection(facts["illiteracy_population"])
    y_min = min(int(f["year"].min()) for f in facts.values())
    y_max = int(max(proj["year"].max(), max(f["year"].max() for f in facts.values())))
    years = pd.DataFrame({"year": range(y_min, y_max + 1)})
    years["decade"] = (years["year"] // 10 * 10).astype(str) + "s"
    years["period_5y"] = years["year"] // 5 * 5
    years.to_csv(OUT / "dim_year.csv", index=False)

    for name, df in facts.items():
        # country/region live in dim_country -> keep facts narrow
        df.drop(columns=["country", "region"]).to_csv(OUT / f"{name}.csv", index=False)
    proj.to_csv(OUT / "literacy_projection.csv", index=False)

    qdir = OUT / "query_outputs"
    qdir.mkdir(exist_ok=True)
    conn = get_connection()
    for q in QUERIES:
        slug = re.sub(r"[^a-z0-9]+", "_", q.title.lower()).strip("_")[:50]
        run_query(q.sql, conn).to_csv(qdir / f"{q.qid[0]}{int(q.qid[1:]):02d}_{slug}.csv", index=False)
    conn.close()

    for p in sorted(OUT.rglob("*.csv")):
        print(f"[ok] {p.relative_to(OUT.parent)}  ({sum(1 for _ in p.open()) - 1} rows)")


if __name__ == "__main__":
    export()
