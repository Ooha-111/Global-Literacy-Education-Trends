# 💡 Key Insights – Global Literacy & Education Trends

All figures come from the executed notebook (`notebooks/Global_Literacy_Analysis.ipynb`) and the
SQL queries in `sql/queries.sql`. Data: Our World in Data, 1990 – 2024 (country level).
Charts are in `reports/figures/`.

## 1. The world has become mostly literate, but progress has slowed
* World literacy rose from **12% in 1820 → 36% in 1950 → 81% in 2000 → 87.7% in 2024**.
* Since 2000 the world has gained only ~7 percentage points: the remaining ~12% of illiterate adults
  live in harder-to-reach groups and countries.

## 2. Africa and South Asia carry the burden
* Average adult literacy (latest observation per country, Q3): Europe **98.3%**, Oceania 95.6%,
  South America 94.9%, North America 91.1%, Asia 89.6%, **Africa 68.7%**.
* Statistical outliers on the low side (below the IQR fence of 43%): South Sudan (27%), Chad (31%),
  Niger, Mali (36%), Afghanistan (37%), Guinea (40%), Burkina Faso and Central African Republic.
* **India alone has ~197 million illiterate adults (2023)**, followed by Pakistan (~61 M), Nigeria (~46 M),
  China (~38 M) and Ethiopia (~30 M) (Q6). Summed over each country's latest survey: **~686 M illiterate adults**.

## 3. A small percentage can still mean huge numbers
* China (3.3% illiterate) still has **~38 M** illiterate adults; Brazil (5.4%) ~9 M, Indonesia (4%) ~8 M,
  Iran (11%) ~8 M. Policy targets must consider absolute head-counts, not only rates.

## 4. Literacy is strongly linked to income – but income is not destiny
* Correlation between log(GDP per capita) and literacy: **r = 0.69** (Spearman 0.69).
* **Over-achievers** (high literacy for their income): Tajikistan, Kiribati, Palestine, Tuvalu, Kyrgyzstan –
  mostly post-Soviet or small island states with universal schooling legacies.
* **Under-achievers**: Chad, Mali, Guinea, Afghanistan, Niger, Côte d'Ivoire – 28–38 pp below what
  their GDP would predict, signalling barriers beyond money (conflict, gender norms, rural access).

## 5. Schooling matters even more than GDP
* Schooling years vs literacy correlation: **r = 0.76** (higher than GDP).
* Global average years of schooling rose from **6.7 (1990) to 9.4 (2020)** (Q9).
* But schooling does not always translate into literacy: Bangladesh, India, Egypt, Ghana and Zambia had
  **7–8+ years of average schooling yet literacy below 85%** → a *quality-of-education* problem.
* Mexico, South Africa and Colombia have > 10 years of schooling but still 1.7–4.5 M illiterate adults (Q11).

## 6. The youth gender gap is closing – except in parts of Africa
* Average youth gap (male − female, pp): Asia fell from **7.5 (1990s) → 1.1 (2020s)**;
  Africa from a peak of **12.4 (2000s) → 3.8 (2020s)**. Europe and the Americas have none (or slightly favour women).
* Widest remaining gaps: Afghanistan (83% male vs 44% female), Chad, Central African Republic, Guinea,
  Niger, Mali, Côte d'Ivoire. 26 countries still have female youth literacy below 80% (Q2).
* Among rich countries (GDP > $30k, 2020) the gap is effectively zero (|gap| < 0.5 pp) (Q13).

## 7. Young people are far more literate than adults → strong generational progress
* Largest youth-minus-adult gaps: Bhutan (+33 pp), Sierra Leone (+29), Nepal (+26), Morocco (+25),
  Ethiopia (+24). These countries will see adult literacy rise automatically as cohorts age.

## 8. Projections (simple linear trend)
| Country | Trend (pp/yr) | 2030 | 2040 |
|---|---|---|---|
| Bangladesh | +1.45 | 88.9% | ~100% |
| Ethiopia | +1.14 | 66.6% | 78.0% |
| India | +0.90 | 85.0% | 94.0% |
| Egypt | +0.89 | 87.7% | 96.5% |
| Pakistan | +0.60 | 66.1% | 72.2% |
| Nigeria | +0.32 | 68.4% | 71.6% |

Pakistan and Nigeria will miss SDG 4.6 (universal youth & adult literacy) by a wide margin without acceleration.

## 9. Crises leave visible marks
* Survey-to-survey declines appear in Cambodia (2020–21), Burkina Faso (2019), Myanmar (2019),
  Senegal, Sierra Leone and Laos – some reflect methodology changes, others conflict and COVID-19 school closures.
* Conflict-affected countries (Afghanistan, Syria, Yemen, Venezuela) show collapsing GDP per capita alongside
  stalled literacy.

## 10. Recommendations by stakeholder
| Stakeholder | Recommendation |
|---|---|
| Governments | Prioritise the education quality gap where schooling ≥ 7 yrs but literacy < 85% (India, Bangladesh, Egypt, Ghana). |
| UNESCO / UNICEF / World Bank | Target the Sahel & Central Africa (Chad, Niger, Mali, Guinea, CAR, South Sudan) – lowest literacy and widest gender gaps. |
| NGOs | Adult-literacy drives where youth ≫ adult literacy (Bhutan, Nepal, Morocco, Ethiopia); girls' education where the gap > 20 pp. |
| CSR / EdTech | Large absolute markets with low cost per learner: India, Pakistan, Nigeria, Bangladesh, Ethiopia. |
| Workforce planners | Fast-improving countries (Bangladesh, Ethiopia, Egypt, India) will add millions of literate workers by 2035. |

## Data caveats
* Literacy figures come from irregular surveys/censuses; not every country reports every year.
* Average years of schooling is published every 5 years; intermediate years are linearly interpolated
  (`schooling_interpolated = 1`) and never extrapolated.
* Illiterate head-counts = illiteracy rate × population aged 15+ (UN WPP via OWID, available up to 2023;
  2024 rows have rates but no head-count).
