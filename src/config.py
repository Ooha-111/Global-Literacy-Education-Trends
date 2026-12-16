"""Central configuration: paths, dataset URLs and analysis settings."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
DB_PATH = ROOT / "data" / "literacy.db"
SQL_DIR = ROOT / "sql"
FIGURES_DIR = ROOT / "reports" / "figures"

OWID_BASE = "https://ourworldindata.org/grapher/"
OWID_PARAMS = "?v=1&csvType=full&useColumnShortNames=true"

# local file name -> OWID grapher slug
DATASETS = {
    "adult_literacy": "literacy-rate-adults",
    "youth_literacy": "literacy-rate-of-young-men-and-women",
    "illiteracy_population": "literate-and-illiterate-world-population",
    "gdp_per_capita": "gdp-per-capita-worldbank",
    "literacy_vs_schooling": "literacy-rates-vs-average-years-of-schooling",
    # Extra dataset (UN WPP via OWID): population by age group, used to turn the
    # illiteracy % (population 15+) into an absolute head-count
    "population_by_age": "population-young-working-elderly",
}

START_YEAR = 1990  # analysis window starts here; end = last year in the data

# Reference value used to normalise schooling years in the Education Index
# (UNDP HDI uses 15 expected / ~15 maximum mean years of schooling).
MAX_SCHOOLING_YEARS = 15.0


def dataset_url(slug: str) -> str:
    return f"{OWID_BASE}{slug}.csv{OWID_PARAMS}"
