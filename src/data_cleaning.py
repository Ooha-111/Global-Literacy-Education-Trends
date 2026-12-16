"""Steps 2-4 - Data understanding, cleaning and feature engineering.

Produces the three cleaned DataFrames required by the project:

* ``df_literacy``        -> adult & youth literacy rates      (literacy_rates)
* ``df_illiteracy``      -> illiterate population data        (illiteracy_population)
* ``df_gdp_schooling``   -> GDP per capita & years of schooling (gdp_schooling)

Each is saved as CSV under ``data/processed``.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

if __package__ in (None, ""):
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from src.config import MAX_SCHOOLING_YEARS, PROCESSED_DIR, RAW_DIR, START_YEAR

# Short, readable names for OWID's long column short-names
RENAME = {
    "entity": "country",
    "code": "iso_code",
    "adult_literacy_rate__population_15plus_years__both_sexes__pct__lr_ag15t99": "adult_literacy_rate",
    "youth_literacy_rate__population_15_24_years__male__pct__lr_ag15t24_m": "youth_literacy_male",
    "youth_literacy_rate__population_15_24_years__female__pct__lr_ag15t24_f": "youth_literacy_female",
    "ny_gdp_pcap_pp_kd": "gdp_per_capita",
    "mf_youth_and_adults__15_64_years__average_years_of_education": "avg_years_schooling",
    "population_historical": "population",
    "population__sex_all__age_0_14__variant_estimates": "pop_0_14",
    "population__sex_all__age_15_64__variant_estimates": "pop_15_64",
    "population__sex_all__age_65plus__variant_estimates": "pop_65plus",
    "owid_region": "region",
}

# Small harmonisation table so the same country is spelled the same everywhere
COUNTRY_NAME_FIXES = {
    "Czechia": "Czech Republic",
    "Cote d'Ivoire": "Côte d'Ivoire",
    "Cape Verde": "Cabo Verde",
    "Swaziland": "Eswatini",
    "Macedonia": "North Macedonia",
}

# OWID uses OWID_* codes for aggregates; these few are real territories
KEEP_OWID_CODES = {"OWID_KOS"}

RATE_COLS = ["adult_literacy_rate", "youth_literacy_male", "youth_literacy_female",
             "literacy_rate", "illiteracy_rate"]


# --------------------------------------------------------------------------- #
# Loading & generic cleaning
# --------------------------------------------------------------------------- #
def load_raw(name: str) -> pd.DataFrame:
    df = pd.read_csv(RAW_DIR / f"{name}.csv")
    return df.rename(columns=RENAME)


def is_country(code: pd.Series) -> pd.Series:
    """True for sovereign countries/territories, False for regions & aggregates."""
    code = code.fillna("")
    return (code.str.len() == 3) | code.isin(KEEP_OWID_CODES)


def basic_clean(df: pd.DataFrame, start_year: int | None = START_YEAR) -> pd.DataFrame:
    """Apply the cleaning steps shared by all datasets."""
    df = df.copy()
    df["country"] = df["country"].str.strip().replace(COUNTRY_NAME_FIXES)
    df = df[is_country(df["iso_code"])]                      # drop aggregates/regions
    if start_year is not None:
        df = df[df["year"] >= start_year]                    # 1990 -> last year
    df = df.drop_duplicates(subset=["iso_code", "year"], keep="last")
    for col in RATE_COLS:                                    # unusual values
        if col in df:
            df.loc[(df[col] < 0) | (df[col] > 100), col] = np.nan
    return df.sort_values(["country", "year"]).reset_index(drop=True)


def region_lookup() -> pd.Series:
    """iso_code -> OWID continent, gathered from every file that has one."""
    frames = [load_raw(n)[["iso_code", "region"]]
              for n in ("gdp_per_capita", "youth_literacy", "literacy_vs_schooling")]
    regions = pd.concat(frames).dropna()
    return regions.groupby("iso_code")["region"].agg(lambda s: s.mode().iat[0])


def population_lookup() -> pd.DataFrame:
    """Total population and population aged 15+ (UN WPP estimates)."""
    pop = basic_clean(load_raw("population_by_age"), start_year=START_YEAR)
    pop["population_15plus"] = pop["pop_15_64"] + pop["pop_65plus"]
    pop["population"] = pop["population_15plus"] + pop["pop_0_14"]
    return pop[["iso_code", "year", "population", "population_15plus"]]


def add_region(df: pd.DataFrame, regions: pd.Series) -> pd.DataFrame:
    df = df.drop(columns=["region"], errors="ignore")
    df.insert(3, "region", df["iso_code"].map(regions).fillna("Unknown"))
    return df


def last_year() -> int:
    """Last year present in the literacy data (upper bound of the analysis)."""
    return int(load_raw("adult_literacy")["year"].max())


# --------------------------------------------------------------------------- #
# The three cleaned DataFrames
# --------------------------------------------------------------------------- #
def build_literacy(regions: pd.Series) -> pd.DataFrame:
    adult = basic_clean(load_raw("adult_literacy"))
    youth = basic_clean(load_raw("youth_literacy")).drop(columns=["region"])
    df = adult.merge(youth, on=["country", "iso_code", "year"], how="outer")
    df = df.dropna(subset=["adult_literacy_rate", "youth_literacy_male",
                           "youth_literacy_female"], how="all")
    df = add_region(df, regions)

    # ---- feature engineering ----
    df["youth_literacy_avg"] = df[["youth_literacy_male", "youth_literacy_female"]].mean(axis=1, skipna=False)
    df["literacy_gender_gap"] = df["youth_literacy_male"] - df["youth_literacy_female"]
    df["adult_youth_gap"] = df["youth_literacy_avg"] - df["adult_literacy_rate"]

    # Literacy Growth Rate: change in adult literacy (percentage points) per
    # year since the previous observation. Surveys are irregular, so we divide
    # by the gap in years rather than assuming consecutive years.
    df = df.sort_values(["iso_code", "year"])
    obs = df.dropna(subset=["adult_literacy_rate"])
    g = obs.groupby("iso_code")
    growth = g["adult_literacy_rate"].diff() / g["year"].diff()
    df["literacy_growth_rate"] = growth.reindex(df.index)

    return df.round(3).sort_values(["country", "year"]).reset_index(drop=True)


def build_illiteracy(regions: pd.Series, population: pd.DataFrame) -> pd.DataFrame:
    df = basic_clean(load_raw("illiteracy_population"))
    df = df.dropna(subset=["literacy_rate", "illiteracy_rate"], how="all")
    # Fill one rate from the other when only one is present (they sum to 100)
    df["illiteracy_rate"] = df["illiteracy_rate"].fillna(100 - df["literacy_rate"])
    df["literacy_rate"] = df["literacy_rate"].fillna(100 - df["illiteracy_rate"])
    df = add_region(df, regions)
    df = df.merge(population, on=["iso_code", "year"], how="left")

    # ---- feature engineering ----
    # "Illiteracy %" is the illiteracy_rate column itself (share of people 15+).
    # Head-counts therefore use the population aged 15 and over.
    df["illiterate_population"] = (df["illiteracy_rate"] / 100 * df["population_15plus"]).round()
    df["literate_population"] = (df["literacy_rate"] / 100 * df["population_15plus"]).round()
    return df.round(3).sort_values(["country", "year"]).reset_index(drop=True)


def _interpolate_by_year(g: pd.DataFrame) -> pd.Series:
    s = pd.Series(g["avg_years_schooling"].to_numpy(), index=g["year"].to_numpy())
    s = s.interpolate(method="index", limit_area="inside")
    return pd.Series(s.to_numpy(), index=g.index)


def build_gdp_schooling(regions: pd.Series, population: pd.DataFrame,
                        literacy_ref: pd.DataFrame, end_year: int) -> pd.DataFrame:
    gdp = basic_clean(load_raw("gdp_per_capita")).drop(columns=["region"])
    sch = basic_clean(load_raw("literacy_vs_schooling")).drop(columns=["region", "population"])
    df = gdp.merge(sch, on=["country", "iso_code", "year"], how="outer")
    df = df[df["year"] <= end_year]

    # Schooling is published every 5 years (1990, 1995, ..., 2020). Linearly
    # interpolate *between* benchmark years only (never extrapolate) and flag it.
    df = df.sort_values(["iso_code", "year"])
    df["schooling_interpolated"] = df["avg_years_schooling"].isna()
    df["avg_years_schooling"] = (
        df.groupby("iso_code", group_keys=False)[["year", "avg_years_schooling"]]
          .apply(_interpolate_by_year)
    )
    df["schooling_interpolated"] &= df["avg_years_schooling"].notna()

    # Literacy: use the series bundled with the schooling file, completed with
    # the illiteracy dataset (same OWID literacy series).
    ref = literacy_ref[["iso_code", "year", "literacy_rate"]].rename(columns={"literacy_rate": "_lit"})
    df = df.merge(ref, on=["iso_code", "year"], how="left")
    df["literacy_rate"] = df["literacy_rate"].combine_first(df.pop("_lit"))

    df = df.dropna(subset=["gdp_per_capita", "avg_years_schooling"], how="all")
    df = add_region(df, regions)
    df = df.merge(population[["iso_code", "year", "population"]], on=["iso_code", "year"], how="left")

    # ---- feature engineering ----
    df["gdp_per_schooling_year"] = df["gdp_per_capita"] / df["avg_years_schooling"].where(df["avg_years_schooling"] > 0)
    schooling_score = (df["avg_years_schooling"] / MAX_SCHOOLING_YEARS).clip(upper=1)
    df["education_index"] = 0.5 * (df["literacy_rate"] / 100) + 0.5 * schooling_score
    df["gdp_growth_rate"] = df.sort_values("year").groupby("iso_code")["gdp_per_capita"].pct_change(fill_method=None) * 100

    cols = ["country", "iso_code", "year", "region", "gdp_per_capita", "gdp_growth_rate",
            "avg_years_schooling", "schooling_interpolated", "literacy_rate", "population",
            "gdp_per_schooling_year", "education_index"]
    return df[cols].round(4).sort_values(["country", "year"]).reset_index(drop=True)


def build_all(save: bool = True) -> dict[str, pd.DataFrame]:
    regions = region_lookup()
    population = population_lookup()
    end_year = last_year()

    df_literacy = build_literacy(regions)
    df_illiteracy = build_illiteracy(regions, population)
    df_gdp_schooling = build_gdp_schooling(regions, population, df_illiteracy, end_year)

    frames = {
        "literacy_rates": df_literacy,
        "illiteracy_population": df_illiteracy,
        "gdp_schooling": df_gdp_schooling,
    }
    if save:
        PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
        for name, df in frames.items():
            df.to_csv(PROCESSED_DIR / f"{name}.csv", index=False)
            print(f"[ok] {name:<22} {df.shape[0]:>5} rows x {df.shape[1]} cols "
                  f"({df['year'].min()}-{df['year'].max()}, {df['iso_code'].nunique()} countries)")
    return frames


if __name__ == "__main__":
    build_all()
