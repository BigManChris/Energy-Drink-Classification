# Classifying Energy Drinks by Their Demand Calendar

This project asks which calendar energy drinks follow, using monthly US Google Trends interest for 31 beverage, fitness and reference terms over 2018–2026. A fitness-positioned product should inherit the New Year calendar of the fitness goods it is sold alongside; an everyday habit should be flat across the year; a refreshment product should follow the weather. Celsius Holdings describes CELSIUS as built around fitness and daily routine, which is a claim about behaviour and so can be checked against revealed demand.

The data is one source throughout, pulled from the endpoints the Trends website itself uses:

- 22 analysis terms: energy brands, drinkable fitness products, sports and hydration drinks, everyday caffeine
- 2 reference terms that check the estimator does what it claims
- 4 entity-resolution terms: the same brands queried as plain words rather than disambiguated topics

The analysis has three layers:

- **Layer 1:** the obvious measure, January divided by the preceding October–December.
  - By group, with standard errors clustered by year.
  - A within-term OLS of log lift on year.
  - And a demonstration, on Celsius, of why the measure cannot be trusted: it conflates trend with season.
- **Layer 2:** the same question, measured against a decomposed seasonal profile.
  - Detrend, then estimate a spike-robust seasonal index for each calendar month.
  - Split that profile into a smooth annual cycle and a January-specific term, so weather and ritual are separated by construction.
  - A positive control — eight drinkable fitness products — establishes that the estimator can find a New Year effect in a beverage at all.
  - Year-block bootstrap on every group estimate; rolling re-estimation to test whether the term is fading.
- **Layer 3:** what the data cannot support.
  - How much the choice of query entity changes the answer.
  - Which brand-level estimates survive leave-one-year-out and a sweep of the detrend window, and which are one month.

## Repository layout

```
├── report.ipynb                 the full report as a notebook
├── data/
│   ├── raw/                     committed panels and the term list
│   └── processed/               intermediate tables produced by the pipeline
├── figures/                     every figure used in the report
├── results/                     model output as .txt
├── scripts/                     the pipeline, run in numbered order
│   ├── 01_fetch_data.py
│   ├── 02_build_panel.py
│   ├── 03_layer1_lift.py
│   ├── 04_layer2_profiles.py
│   ├── 05_layer2_harmonics.py
│   ├── 06_entity_check.py
│   ├── 07_brand_robustness.py
│   ├── 08_rolling.py
│   ├── 09_figures.py
│   └── run_all.py               runs steps 02–09
└── src/bev_seasonality/         shared code used by the scripts
    ├── config.py                sample, thresholds, groups, palette, paths
    ├── trends.py                loading, quantisation trim, inclusion filter
    ├── seasonality.py           detrending and spike-robust seasonal profiles
    ├── lift.py                  Layer 1 January lift and the trend test
    ├── harmonics.py             annual cycle vs January spike, Huber fit, bootstrap
    ├── entity.py                topic versus keyword comparison
    └── plots.py                 all figures
```

All settings, such as the sample window, the quantisation floor, the 48-month minimum, the 13-month trend window, the spike threshold, the rolling window and the bootstrap replications, are in `src/bev_seasonality/config.py`.

## The report

**`report.ipynb`** is the full write-up as a Jupyter notebook. It covers the question, data, methods, equations, results tables, figures and conclusions, and every number is computed live from `data/`. Open it in VS Code or Jupyter and choose **Run All**.

## Getting started

```bash
pip install -r requirements.txt

python scripts/run_all.py         # run the full analysis (steps 02–09)
```

The panels are committed, so `run_all.py` works straight after cloning without downloading anything. `01_fetch_data.py` re-pulls from Trends if you want to extend the sample or change `data/raw/trends_terms.csv`; it writes to a separate `_refresh.csv` so it cannot overwrite the committed data, because Trends returns a *sample* of searches and a re-pull will not reproduce the numbers exactly.

## Data

| Data | Source | File |
|---|---|---|
| Monthly US interest, 14 beverage and reference terms | [Google Trends](https://trends.google.com), `explore` + `widgetdata/multiline` | `data/raw/google_trends_monthly.csv` |
| Monthly US interest, 13 fitness-drink, sports-drink and fitness-energy terms | same | `data/raw/google_trends_fitness_drinks.csv` |
| Monthly US interest, 4 entity-resolution terms | same | `data/raw/google_trends_entities.csv` |
| Term list: query string, query type, group, notes | hand-coded | `data/raw/trends_terms.csv` |

Sample: 2018-01 to 2026-10, 106 months, geo US. Every term was pulled in its own request so that each series uses the full 0–100 range; the cost is that **levels are not comparable across terms**, which is fine for seasonality and rules out any statement here about relative size. Brands are queried as Freebase topics rather than keywords — Celsius is `/g/1jcsn7cc3`, the drink, not the temperature unit; Red Bull is `/m/0gl8r`, the drink, not the racing team. Every query string is recorded in `trends_terms.csv`.

Two corrections a pageview analysis would need are deliberately absent, because a Trends value is a share of searches within its own month: no days-in-month adjustment, since month length cancels, and no platform traffic index, since there is no site-wide drift to remove. What Trends adds instead is quantisation — each series is rescaled to 100 at its own maximum and rounded to integers, so a series that was small early on is quantised almost to nothing. A series therefore starts at the first month after which a 7-month rolling median stays above 10, and must have 48 months left. Three terms fail that and are reported rather than used.

## Method

Figure `figures/method_flowchart.png` summarises the Layer 2 pipeline.

**Layer 1** — `03_layer1_lift.py`

$$\text{lift}(i,y) = \frac{\text{interest in January of } y}{\frac{1}{3}\sum\text{interest over October–December of } y-1}$$

reported by group with standard errors clustered by year, because every term shares whatever happened in a given January. The narrowing test is $\log \text{lift}(i,y) = \alpha_i + \beta(y - y_0) + \varepsilon$ with term fixed effects. The script then shows the measure failing on Celsius: its lift falls every year after 2023, which looks like a fading ritual and is in fact a decelerating trend sitting inside the ratio.

**Layer 2** — `04_layer2_profiles.py`, `05_layer2_harmonics.py`, `08_rolling.py`

Log interest is detrended with a 13-month centred rolling median. The seasonal index of a month is the **median** residual for that calendar month; a point more than $\log 2.5$ from its own month's index is flagged as a spike and the profile re-estimated without it. Taking the median by calendar month first means a spike that recurs every year survives as seasonality, while a one-off event does not.

Each profile is then split:

$$s(m) = c + a_1\cos\tfrac{2\pi m}{12} + b_1\sin\tfrac{2\pi m}{12} + a_2\cos\tfrac{4\pi m}{12} + b_2\sin\tfrac{4\pi m}{12} + \gamma\,\mathbb{1}[m=\text{Jan}] + e(m)$$

fitted by Huber M-regression on the twelve profile points. Weather is smooth and is absorbed by the harmonics, so $\gamma$ is the part of January that weather-shaped seasonality cannot explain. The first harmonic gives an amplitude $\sqrt{a_1^2+b_1^2}$ and a phase — how seasonal a series is, and when it peaks.

Group-level $\gamma$ gets a year-block bootstrap: whole calendar years are resampled, the profile re-estimated and $\gamma$ refitted, 600 times. Resampling years keeps each January with its surrounding months. `08_rolling.py` re-estimates everything inside 48-month windows stepped six months.

The specification check is printed at the top of `results/layer2_harmonics.txt`: hot chocolate must come out with a large winter-peaking annual amplitude and a January term near zero, and the New Year's resolution term the reverse. It does, −0.324 against +2.245.

**Layer 3** — `06_entity_check.py`, `07_brand_robustness.py`

The same brand is queried as a disambiguated topic and as a plain string, with platform, sample and estimator held constant, so whatever differs is the entity. Separately, every brand-level January term is re-estimated with each year dropped in turn and across detrend windows from 7 to 21 months.

## Results

- **The test has power.** All eight drinkable fitness terms carry a positive January term (sign test p = 0.0039), group mean **+14.9 log points** [+9.5, +23.2] — larger than the gym and creatine terms themselves.
- **Energy drinks carry none.** Mainstream energy sits at **−0.9** [−9.2, +5.9]. Because of the control, that is an informative null rather than a failure to measure.
- **Sports and hydration drinks carry none either**, at −1.4, with annual amplitudes of 0.14 to 0.29 peaking in **July**. Hydration follows the weather.
- **Celsius is one month.** Its headline +8.7 rests entirely on January 2023, the series' own all-time peak during its viral growth phase: the Januaries run −0.061, +0.000, **+0.478**, +0.000, −0.116, −0.050, the median residual is negative, and the sign flips across detrend windows.
- **Alani Nu is not measurable.** It grows 5.3× inside its own sample, so trend and season are confounded at the January frequency. The estimate spans −0.086 to +0.136 on the window alone and −0.044 to +0.408 on leave-one-year-out, and its annual amplitude of 0.007 is the lowest in the panel.
- **A daily routine should be flat, and Celsius is not.** Annual amplitudes: coffee 0.032, Monster 0.028, Red Bull 0.027, **Celsius 0.102** — the most seasonal brand term here, peaking in June. Neither half of "built around fitness and daily routine" appears in the demand calendar.
- **Entity choice is worth more than most modelling choices.** Querying Celsius as a plain word rather than the drink topic moves its peak from **June to December** and nearly doubles its January term, because the temperature unit is looked up when it is cold. It bites where a brand name is also an ordinary word, and barely at all for Red Bull, where almost everyone typing the name means the drink.
- **What the calendar separates** is body-composition goods, which spike in January and peak again in June, from refreshment goods, which follow temperature. Celsius sits with refreshment.

Effect sizes are small in absolute terms: +14.9 log points on one month is roughly 1.2% of annual volume. The finding is about the **quality** of demand — occasion-driven rather than habit-anchored — not about its level or growth rate.

## Changes from the original analysis

This repo is a rewrite. Four things changed materially, and the reasons are kept because each is a way the first version was wrong.

1. **Wikipedia pageviews were dropped as a second source.** The first version ran the same estimator on Wikipedia and on Trends and reported the disagreement. Wikipedia loses on three counts: its namespace forces one article per name, so Celsius, Alani Nu and Celsius Holdings collapse into a single corporate page whose traffic moves on earnings news; its traffic halved over the sample; and its seasonality is systematically damped, with amplitudes 0.43 of the Trends figure for youth-skewing terms against 0.90 for general ones, consistent with a readership that researches rather than consumes. The entity lesson it taught is now demonstrated inside Trends instead, where the platform is held constant.
2. **The "resolution factor" was measuring winter.** The first specification projected each seasonal profile onto the shape of the New Year's resolution series as a ritual factor. Resolutions peak in the same weeks as the cold, so the factor loaded winter drinks above every gym term — the two reference profiles correlate strongly, which is printed in `results/layer2_harmonics.txt`. The harmonic split replaced it because it separates a smooth winter cycle from a one-month spike by construction.
3. **The brand-level result did not survive leave-one-year-out.** Celsius's January term looked like support for the fitness positioning until the Januaries were listed. It is one month, and `07_brand_robustness.py` now runs that check on every brand before any of them is quoted.
4. **The reference terms were being filtered out of their own specification check.** The quantisation trim dropped *new year resolution* (median 3) and *hot chocolate* (median 11), so the check silently printed nothing. Reference and entity terms are spiky or contaminated by construction and are now exempt from the trim.

### Open issues to consider

- **No proxy validation.** Nothing here establishes that search interest tracks consumption. The decisive test is whether quarterly-aggregated interest predicts reported quarterly revenue for the long clean comparables — Monster, Starbucks, Keurig Dr Pepper — with a panel regression against an autoregressive baseline. If it does not, the whole exercise is descriptive and should say so.
- **Eight of 31 series peak in April 2026.** A Trends value is a share of searches, so unrelated terms should not reach their all-time maximum together. The spike flagging keeps it out of the profiles and it is an April rather than a January, so the headline is untouched, but the recent levels should not be read before this is understood. Printed as the shared-peak diagnostic in `results/panel_quality.txt`.
- **Trends returns a sample.** Re-pulling the same query does not reproduce the same numbers, so none of this is exactly replicable from the source — only from the committed files.
- **Levels are not comparable across terms**, because each was pulled alone. Any cross-term statement about size would need a common anchor term in every request.
- **The January term is a single dummy.** If the ritual window is really the first three weeks of January, monthly data cannot see it and the estimate is diluted toward zero. Weekly data is available from the same endpoint.
- **Brand terms are too short.** Celsius has six usable Januaries and Alani Nu five, against eight for the category terms. Any brand-level claim here is a hypothesis for scanner data to test, not a finding.
- **Overlapping rolling windows.** Successive 48-month windows share 42 months, so the trend t-statistics on the rolling series are badly overstated. The direction is the result; the significance is decoration.
- **Search is not demand.** Someone searching for Monster Energy is not buying one. The step from a calendar of attention to a calendar of consumption is an assumption throughout.
