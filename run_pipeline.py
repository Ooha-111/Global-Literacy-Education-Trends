"""Run the full pipeline: collect -> clean & engineer -> load SQL -> run queries.

    python run_pipeline.py            # uses committed raw data if present
    python run_pipeline.py --download # force a fresh download from OWID
"""
import argparse

from src.data_cleaning import build_all
from src.data_collection import download_all
from src.database import build_sqlite, get_connection, run_query, write_insert_script
from src.powerbi_export import export as export_powerbi
from src.queries import QUERIES

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--download", action="store_true", help="re-download raw data")
    args = parser.parse_args()

    print("== 1. Data collection ==")
    download_all(force=args.download)
    print("\n== 2-4. Cleaning & feature engineering ==")
    build_all()
    print("\n== 5. SQL storage ==")
    build_sqlite()
    write_insert_script()
    print("\n== 7. SQL queries ==")
    conn = get_connection()
    for q in QUERIES:
        df = run_query(q.sql, conn)
        print(f"\n{q.label}  ->  {len(df)} rows")
        print(df.head(10).to_string(index=False))
    conn.close()
    print("\n== Power BI data model ==")
    export_powerbi()
