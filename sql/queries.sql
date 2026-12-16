-- ============================================================
-- Global Literacy & Education Trends - analysis queries
-- Portable SQL (MySQL 8+ / SQLite 3.25+). Same queries are
-- available programmatically in src/queries.py.
-- ============================================================

-- ---------------- literacy_rates ----------------

-- Q1. Top 5 countries with highest adult literacy in 2020
SELECT country, region, adult_literacy_rate
FROM literacy_rates
WHERE year = 2020 AND adult_literacy_rate IS NOT NULL
ORDER BY adult_literacy_rate DESC
LIMIT 5;

-- Q2. Countries where female youth literacy < 80% (latest observation per country)
WITH latest AS (
    SELECT iso_code, MAX(year) AS year
    FROM literacy_rates
    WHERE youth_literacy_female IS NOT NULL
    GROUP BY iso_code
)
SELECT l.country, l.region, l.year, l.youth_literacy_female, l.youth_literacy_male
FROM literacy_rates l
JOIN latest t ON t.iso_code = l.iso_code AND t.year = l.year
WHERE l.youth_literacy_female < 80
ORDER BY l.youth_literacy_female;

-- Q3. Average adult literacy per continent (OWID region), latest observation per country
WITH latest AS (
    SELECT iso_code, MAX(year) AS year
    FROM literacy_rates
    WHERE adult_literacy_rate IS NOT NULL
    GROUP BY iso_code
)
SELECT l.region,
       COUNT(*)                            AS countries,
       ROUND(AVG(l.adult_literacy_rate), 2) AS avg_adult_literacy,
       ROUND(MIN(l.adult_literacy_rate), 2) AS min_adult_literacy,
       ROUND(MAX(l.adult_literacy_rate), 2) AS max_adult_literacy
FROM literacy_rates l
JOIN latest t ON t.iso_code = l.iso_code AND t.year = l.year
GROUP BY l.region
ORDER BY avg_adult_literacy DESC;

-- ---------------- illiteracy_population ----------------

-- Q4. Countries with illiteracy % > 20% in 2000
SELECT country, region, illiteracy_rate, illiterate_population
FROM illiteracy_population
WHERE year = 2000 AND illiteracy_rate > 20
ORDER BY illiteracy_rate DESC;

-- Q5. Trend of illiteracy % for India (2000-2020)
SELECT year, illiteracy_rate, illiterate_population
FROM illiteracy_population
WHERE country = 'India' AND year BETWEEN 2000 AND 2020
ORDER BY year;

-- Q6. Top 10 countries with largest illiterate population in the last year (latest observation per country)
-- Literacy surveys are irregular, so "last year" = each country's most recent year with a head-count.
WITH latest AS (
    SELECT iso_code, MAX(year) AS year
    FROM illiteracy_population
    WHERE illiterate_population IS NOT NULL
    GROUP BY iso_code
)
SELECT i.country, i.region, i.year, i.illiteracy_rate, i.illiterate_population
FROM illiteracy_population i
JOIN latest t ON t.iso_code = i.iso_code AND t.year = i.year
ORDER BY i.illiterate_population DESC
LIMIT 10;

-- ---------------- gdp_schooling ----------------

-- Q7. Countries with avg_years_schooling > 7 and gdp_per_capita < 5000
SELECT country, region, year, avg_years_schooling, gdp_per_capita
FROM gdp_schooling
WHERE avg_years_schooling > 7 AND gdp_per_capita < 5000
ORDER BY year DESC, avg_years_schooling DESC;

-- Q8. Rank countries by GDP per schooling year for 2020
SELECT RANK() OVER (ORDER BY gdp_per_schooling_year DESC) AS rank_no,
       country, region, gdp_per_capita, avg_years_schooling, gdp_per_schooling_year
FROM gdp_schooling
WHERE year = 2020 AND gdp_per_schooling_year IS NOT NULL
ORDER BY rank_no;

-- Q9. Global average schooling years per year (benchmark years only)
SELECT year,
       COUNT(*)                            AS countries,
       ROUND(AVG(avg_years_schooling), 2)  AS global_avg_schooling
FROM gdp_schooling
WHERE avg_years_schooling IS NOT NULL AND schooling_interpolated = 0
GROUP BY year
ORDER BY year;

-- ---------------- Join queries ----------------

-- Q10. Top 10 countries in 2020 with highest GDP per capita but < 6 years of schooling
SELECT g.country, g.region, g.gdp_per_capita, g.avg_years_schooling, l.adult_literacy_rate
FROM gdp_schooling g
LEFT JOIN literacy_rates l ON l.iso_code = g.iso_code AND l.year = g.year
WHERE g.year = 2020 AND g.avg_years_schooling < 6 AND g.gdp_per_capita IS NOT NULL
ORDER BY g.gdp_per_capita DESC
LIMIT 10;

-- Q11. High illiterate population despite > 10 average years of schooling
SELECT i.country, i.year, g.avg_years_schooling, i.illiteracy_rate, i.illiterate_population
FROM illiteracy_population i
JOIN gdp_schooling g ON g.iso_code = i.iso_code AND g.year = i.year
WHERE g.avg_years_schooling > 10 AND i.illiterate_population >= 100000
ORDER BY i.illiterate_population DESC
LIMIT 15;

-- Q12. Literacy vs GDP per capita growth for India over the last 20 years
SELECT g.year,
       ROUND(g.gdp_per_capita, 0)  AS gdp_per_capita,
       ROUND(g.gdp_growth_rate, 2) AS gdp_growth_pct,
       COALESCE(l.adult_literacy_rate, i.literacy_rate) AS adult_literacy_rate,
       l.youth_literacy_avg
FROM gdp_schooling g
LEFT JOIN literacy_rates l        ON l.iso_code = g.iso_code AND l.year = g.year
LEFT JOIN illiteracy_population i ON i.iso_code = g.iso_code AND i.year = g.year
WHERE g.country = 'India'
  AND g.year > (SELECT MAX(year) FROM gdp_schooling WHERE country = 'India') - 20
ORDER BY g.year;

-- Q13. Youth literacy male vs female gap for countries with GDP per capita > $30,000 in 2020
SELECT l.country, l.region, ROUND(g.gdp_per_capita, 0) AS gdp_per_capita,
       l.youth_literacy_male, l.youth_literacy_female, l.literacy_gender_gap
FROM literacy_rates l
JOIN gdp_schooling g ON g.iso_code = l.iso_code AND g.year = l.year
WHERE l.year = 2020 AND g.gdp_per_capita > 30000
  AND l.literacy_gender_gap IS NOT NULL
ORDER BY ABS(l.literacy_gender_gap) DESC;
