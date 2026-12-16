"""Step 1 - Dataset collection.

Downloads the Our World in Data (OWID) CSV files into ``data/raw``.

Note: OWID URLs can be blocked on some local networks. If downloads fail,
run this script (or the first notebook cells) in Google Colab and copy the
CSVs into ``data/raw``. A snapshot of the raw files is committed to the repo,
so the rest of the pipeline works offline.
"""
import argparse
import sys

import requests

if __package__ in (None, ""):
    sys.path.append(str(__import__("pathlib").Path(__file__).resolve().parents[1]))

from src.config import DATASETS, RAW_DIR, dataset_url

HEADERS = {"User-Agent": "Mozilla/5.0 (literacy-analysis-project)"}


def download_all(force: bool = False) -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    for name, slug in DATASETS.items():
        target = RAW_DIR / f"{name}.csv"
        if target.exists() and not force:
            print(f"[skip] {target.name} already exists")
            continue
        url = dataset_url(slug)
        print(f"[get ] {url}")
        resp = requests.get(url, headers=HEADERS, timeout=60)
        resp.raise_for_status()
        target.write_bytes(resp.content)
        print(f"[ok  ] saved {target.name} ({len(resp.content) / 1024:.0f} KB)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="re-download existing files")
    download_all(force=parser.parse_args().force)
