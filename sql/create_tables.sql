-- ============================================================
-- Global Literacy & Education Trends - table definitions
-- Portable SQL: runs on MySQL 8+ and SQLite 3.25+
-- ============================================================

DROP TABLE IF EXISTS literacy_rates;
DROP TABLE IF EXISTS illiteracy_population;
DROP TABLE IF EXISTS gdp_schooling;

-- Adult & youth literacy rates (+ engineered features)
CREATE TABLE literacy_rates (
    country               VARCHAR(100) NOT NULL,
    iso_code              VARCHAR(10)  NOT NULL,
    year                  INT          NOT NULL,
    region                VARCHAR(50),
    adult_literacy_rate   DECIMAL(6,3),   -- % of population 15+
    youth_literacy_male   DECIMAL(6,3),   -- % of males 15-24
    youth_literacy_female DECIMAL(6,3),   -- % of females 15-24
    youth_literacy_avg    DECIMAL(6,3),   -- mean of male & female youth literacy
    literacy_gender_gap   DECIMAL(6,3),   -- male - female youth literacy (pp)
    adult_youth_gap       DECIMAL(6,3),   -- youth avg - adult literacy (pp)
    literacy_growth_rate  DECIMAL(8,3),   -- pp change per year since previous observation
    PRIMARY KEY (iso_code, year)
);

-- Literate / illiterate share and head-count
CREATE TABLE illiteracy_population (
    country               VARCHAR(100) NOT NULL,
    iso_code              VARCHAR(10)  NOT NULL,
    year                  INT          NOT NULL,
    region                VARCHAR(50),
    illiteracy_rate       DECIMAL(6,3),   -- Illiteracy %
    literacy_rate         DECIMAL(6,3),
    population            BIGINT,         -- total population
    population_15plus     BIGINT,         -- population aged 15+ (base of the rates)
    illiterate_population BIGINT,         -- illiteracy_rate x population_15plus
    literate_population   BIGINT,
    PRIMARY KEY (iso_code, year)
);

-- GDP per capita & average years of schooling (+ engineered features)
CREATE TABLE gdp_schooling (
    country                VARCHAR(100) NOT NULL,
    iso_code               VARCHAR(10)  NOT NULL,
    year                   INT          NOT NULL,
    region                 VARCHAR(50),
    gdp_per_capita         DECIMAL(14,4), -- PPP, constant international $
    gdp_growth_rate        DECIMAL(10,4), -- % change vs previous year
    avg_years_schooling    DECIMAL(6,3),  -- population 15-64
    schooling_interpolated BOOLEAN,       -- TRUE when filled between 5-year benchmarks
    literacy_rate          DECIMAL(6,3),
    population             BIGINT,
    gdp_per_schooling_year DECIMAL(14,4), -- GDP per capita / years of schooling
    education_index        DECIMAL(6,4),  -- 0.5*literacy + 0.5*schooling/15 (0-1)
    PRIMARY KEY (iso_code, year)
);

CREATE INDEX idx_lit_country  ON literacy_rates (country);
CREATE INDEX idx_illit_country ON illiteracy_population (country);
CREATE INDEX idx_gdp_country  ON gdp_schooling (country);
