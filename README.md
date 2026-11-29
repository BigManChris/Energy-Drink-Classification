# Fitness Ritual or Everyday Habit? Seasonality of Beverage Attention, 2018–2026

This project tests which calendar energy drinks follow. A fitness-positioned product should inherit the New Year calendar of the fitness goods it is sold alongside; an everyday habit should be flat across the year; a refreshment product should follow the weather. The question matters because Celsius Holdings' management describes CELSIUS as built around fitness and daily routine, and that is a claim about behaviour which revealed demand can be checked against.

It combines three public attention series:

- monthly Wikipedia pageviews for 37 beverage, fitness and reference articles
- monthly US Google Trends interest for 27 beverage, fitness and reference terms
- a control group of eight drinkable fitness products, which establishes whether the test has power at all

The analysis has three layers:

- **Layer 1:** a first pass using the obvious measure, January divided by the preceding October–December.
  - Computed on raw views and on views adjusted for a common traffic index.
  - A within-article OLS of log lift on year, to test whether any premium is narrowing.
- **Layer 2:** the same question, measured against a decomposed seasonal profile.
  - Detrend, then estimate a spike-robust seasonal index for each calendar month.
  - Split that profile into a smooth annual cycle and a January-specific term, so weather and ritual are separated by construction.
  - Re-estimate in rolling windows to test whether the ritual term is fading.
- **Layer 3:** the same estimator on Google Trends, which separates the brands and removes the confounds that Wikipedia's article titles introduce.
  - Adds drinkable fitness products, sports and hydration drinks, and fitness-positioned energy brands.
  - Year-block bootstrap, leave-one-year-out and trend-window sensitivity on every brand-level estimate.

## Repository layout

```
├── report.ipynb                 the full report as a notebook
├── data/
│   ├── raw/                     committed inputs (01_fetch_data.py refreshes)
│   └── processed/               intermediate tables produced by the pipeline
├── figures/                     every figure used in the report
├── results/                     model output as .txt
├── scripts/                     the pipeline, run in numbered order
│   ├── 01_fetch_data.py
│   ├── 02_build_panel.py
│   ├── 03_layer1_lift.py
│   ├── 04_layer2_seasonal.py
│   ├── 05_layer2_harmonics.py
│   ├── 06_rolling.py
│   ├── 07_figures.py
│   ├── 08_layer3_trends.py
│   └── run_all.py               runs steps 02–08
└── src/bev_seasonality/         shared code used by the scripts
    ├── config.py                sample, thresholds, groups, palette, paths
    ├── panel.py                 views per day, traffic index, inclusion filter
    ├── seasonality.py           detrending and spike-robust seasonal profiles
    ├── lift.py                  Layer 1 January lift and the trend test
    ├── harmonics.py             Layer 2 annual cycle vs January spike
    ├── factors.py               Huber regression; the rejected factor model
    ├── trends.py                Layer 3 Google Trends panel
    └── plots.py                 all figures
```

All settings, such as the sample window, the 48-month inclusion filter, the 13-month trend window, the spike threshold, the rolling window and the bootstrap replications, are in `src/bev_seasonality/config.py`.

## The report

**`report.ipynb`** is the full write-up as a Jupyter notebook. It covers the question, datasets, methods, equations, results tables, figures and conclusions, and every number is computed live from `data/`. Open it in VS Code or Jupyter and choose **Run All**.

## Getting started

```bash
pip install -r requirements.txt

python scripts/run_all.py         # run the full analysis (steps 02–08)
```

The raw panels are committed, so `run_all.py` works straight after cloning, without downloading anything. `01_fetch_data.py` re-downloads the Wikipedia panel if you want to extend the sample or change `data/raw/articles.csv`; `--fundamentals` additionally pulls quarterly revenue from SEC XBRL for the validation described under open issues. The Google Trends panels were collected through the public `explore` and `widgetdata/multiline` endpoints, one request per term so that each series uses the full 0–100 range; they are committed because that interface rate-limits heavily.

## Data sources

| Data | Source | File |
|---|---|---|
| Monthly pageviews, 27 beverage and fitness articles | [Wikimedia REST pageviews API](https://wikimedia.org/api/rest_v1/), `en.wikipedia`, all-access, `user` agent | `data/raw/wiki_pageviews_monthly_a.csv` |
| Monthly pageviews, 10 comparator and factor-proxy articles | same | `data/raw/wiki_pageviews_monthly_b.csv` |
| Monthly US search interest, 14 beverage and reference terms | [Google Trends](https://trends.google.com), Freebase topics where available | `data/raw/google_trends_monthly.csv` |
| Monthly US search interest, 13 fitness-drink, sports-drink and fitness-energy terms | same | `data/raw/google_trends_fitness_drinks.csv` |
| Article grouping and confound notes | hand-coded | `data/raw/articles.csv` |
| Quarterly revenue (optional, unused) | [SEC XBRL company concepts](https://data.sec.gov/) | `data/raw/sec_quarterly_revenue.csv` (ignored) |

Sample: 2018-01 to 2026-10, 106 months. An article enters the main Wikipedia results with at least 48 months of history and a median of at least 30 views per day; four fail that and are reported separately. A Trends series starts at the first month after which its rolling median stays above 10, which drops the integer-quantised early tail. Brand terms are Freebase topics rather than keywords, so Celsius is the drink (`/g/1jcsn7cc3`) and not the temperature unit, and Red Bull is the drink (`/m/0gl8r`) and not the racing team.

## Method

**Layer 1**

- `02_build_panel.py` converts counts to **views per day**, because February is ten percent shorter than January and raw monthly counts manufacture a ten percent January lift in every series. It then divides out a common traffic index, the cross-sectional median of each article's traffic relative to its own median, because English Wikipedia traffic halved across the sample and a within-year ratio inherits that drift.
- `03_layer1_lift.py` computes, for each article and year,

  $$\text{lift}(i,y) = \frac{\text{views/day in January of } y}{\frac{1}{3}\sum\text{views/day over October–December of } y-1}$$

  reported raw and adjusted, with standard errors clustered by year. The narrowing test is $\log \text{lift}(i,y) = \alpha_i + \beta (y - y_0) + \varepsilon$ with article fixed effects.

**Layer 2**

- `04_layer2_seasonal.py` detrends log views per day with a 13-month centred rolling median. The seasonal index of a month is the **median** residual for that calendar month; a point more than $\log 2.5$ from its own month's index is flagged as a news spike and the profile re-estimated without it. Taking the median by calendar month first means a recurring spike — yoga every June, for International Yoga Day — survives as seasonality while a one-off news event does not.
- `05_layer2_harmonics.py` splits each profile,

  $$s(m) = c + a_1\cos\tfrac{2\pi m}{12} + b_1\sin\tfrac{2\pi m}{12} + a_2\cos\tfrac{4\pi m}{12} + b_2\sin\tfrac{4\pi m}{12} + \gamma\,\mathbb{1}[m=\text{Jan}] + e(m)$$

  fitted by Huber M-regression on the twelve profile points. Weather is smooth and is absorbed by the harmonics, so $\gamma$ is the part of January that weather-shaped seasonality cannot explain. The first harmonic also yields an amplitude $\sqrt{a_1^2+b_1^2}$ and a phase, that is, how seasonal a series is and when it peaks. Group-level $\gamma$ gets a year-block bootstrap: whole calendar years are resampled, the profile re-estimated and $\gamma$ refitted, 600 times.
- `06_rolling.py` re-estimates both the profile and its decomposition inside 48-month windows stepped six months.

**Layer 3**

- `08_layer3_trends.py` runs the same estimator on Google Trends. Two Layer 1 corrections are deliberately **not** carried over: a Trends value is already a share of searches within its own month, so month length cancels and there is no platform-wide drift to remove. It adds the positive control — eight drinkable fitness products — and three robustness tests on every brand-level estimate: a leave-one-year-out, a trend-window sensitivity across 7 to 21 months, and the shared-peak diagnostic described under open issues.

Figure `figures/method_flowchart.png` summarises the Layer 2 pipeline.

The specification check is printed at the top of `results/layer2_harmonics.txt` and `results/layer3_google_trends.txt`: hot chocolate must come out with a large winter-peaking annual amplitude and a January term near zero, and the New Year's resolution article the reverse. It does, +0.027 against +2.003 on Wikipedia and −0.324 against +2.245 on Trends.

## Results

- **The test has power.** All eight drinkable fitness terms carry a positive January term (sign test p = 0.0039), group mean **+14.9 log points** [+9.5, +23.0] — larger than the gym and creatine terms themselves.
- **Energy drinks carry none.** Mainstream energy sits at **−0.9** [−8.2, +5.0]. Because of the control, this is an informative null rather than a failure to measure.
- **Neither does Celsius.** Its headline +8.7 is one month: January 2023, the series' all-time peak during its viral growth phase. The median January residual is −0.025, dropping that year leaves +0.034, and the estimate flips sign across detrend windows. C4 Energy, the most explicitly gym-positioned energy brand in the panel, is −6.8.
- **Alani Nu is not measurable.** It grew 5.3× inside its own sample; the January term ranges −0.086 to +0.136 on the detrend window alone and −0.044 to +0.408 on leave-one-year-out, and its annual amplitude of 0.007 is the lowest in the panel. Trend and seasonality are not separable at the January frequency for a brand mid-launch. This is reported rather than given a number.
- **A daily routine should be flat, and Celsius is not.** Annual amplitudes: coffee 0.032, Monster 0.028, Red Bull 0.027, **Celsius 0.102** — the most seasonal brand term in the panel, peaking in June. Neither half of "built around fitness and daily routine" appears in the demand calendar.
- **What the calendar separates** is body-composition goods, which spike in January and peak again in June, from refreshment goods, which follow temperature. Sports and hydration drinks sit at −1.7 with amplitudes of 0.14 to 0.29 peaking in July. Celsius sits with refreshment.

Effect sizes are small in absolute terms: +14.9 log points on one month is roughly 1.2% of annual volume. The finding is about the **quality** of demand — occasion-driven rather than habit-anchored — not about its level or growth rate.

## Changes from the original analysis

This repo is a clean rewrite. Four results changed materially during it, and the reasons are kept here because each is a way the first version was wrong.

1. **The "resolution factor" was measuring winter.** The first specification projected each seasonal profile onto the shape of the *New Year's resolution* article, with *Air conditioning* orthogonalised against it as a heat factor. Resolutions peak in the same weeks as the cold, so under that specification hot chocolate (+0.250) and tea (+0.061) loaded on the supposed resolution factor above every gym article. The harmonic decomposition replaced it because it separates a smooth winter cycle from a one-month spike by construction. The rejected model is retained in `factors.py` and its output in the appendix of `results/layer2_harmonics.txt`.
2. **A Formula One team produced a confident wrong answer.** On Wikipedia the energy-drink group showed a January deficit of −12.2 log points, significant and stable. Most of it was Red Bull, whose article shares a name with a racing team whose season starts in March. Layer 3 uses the drink-specific Trends topic and the group estimate collapses to −0.9. The Wikipedia figure is kept in the repo as the worked example of a naming collision surviving every robustness check that did not change data source.
3. **The brand-level result did not survive leave-one-year-out.** Celsius's +8.7 January term looked like support for the fitness positioning until the Januaries were listed: −0.061, +0.000, **+0.478**, +0.000, −0.116, −0.050. Five of six at or below zero, and the estimate rests entirely on January 2023.
4. **The reference series were being filtered out of their own specification check.** The Trends level filter dropped *new year resolution* (median 3) and *hot chocolate* (median 11), so the specification check in `08_layer3_trends.py` silently printed nothing. Reference-group terms are spiky by construction and are now exempt from the level trim.

### Open issues to consider

- **No proxy validation.** `01_fetch_data.py --fundamentals` downloads quarterly revenue for CELH, MNST, SBUX, KDP and KO and nothing consumes it. Given that the two attention sources disagree by 8 log points for fitness goods and flip sign for energy drinks, the decisive test is whether *either* tracks reported quarterly revenue for the long clean comparables. If one does and the other does not, that settles which to believe; if neither does, the attention layer is descriptive and should say so.
- **Seven of 27 Trends series peak in April 2026.** A Trends value is a share of searches, so unrelated terms should not reach their all-time maximum together. The spike flagging keeps it out of the profiles and it is an April rather than a January, so the headline is untouched, but the recent levels should not be read before this is understood. Counts are printed as the shared-peak diagnostic in `results/layer3_google_trends.txt`.
- **The traffic index is built from the articles it normalises.** A group large enough to move the cross-sectional median partially normalises itself, and the fitness group is 13 of 33 included articles. A disjoint set of neutral articles would be cleaner.
- **The January term is a single dummy.** If the ritual window is really the first three weeks of January, monthly data cannot see it and the estimate is diluted toward zero. Weekly pageviews are available from the same API.
- **Brand terms are too short for this estimator.** Celsius has six usable Januaries and Alani Nu five, against eight for every category term. Any brand-level seasonal claim here is a hypothesis for scanner data to test, not a finding.
- **Overlapping rolling windows.** Successive 48-month windows share 42 months, so the trend t-statistics on the rolling series are badly overstated. The direction is the result; the significance is decoration.
- **Attention is not demand.** Someone reading about Monster Energy, or searching for it, is not buying one. The step from a calendar of attention to a calendar of consumption is an assumption throughout.
