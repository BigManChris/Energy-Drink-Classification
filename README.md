# What Kind of Drink Is Celsius?

Every drink has a shape to its year — which months are busy, which are quiet. Protein powder spikes every January. Hot chocolate peaks in December. Gatorade peaks in July.

So instead of arguing about how Celsius is positioned, you can look at the shape of its year and ask which other drinks it resembles. This does that, for 27 search terms collected from Google Trends, 2018–2026 — 24 of which have enough history to use.

**The method places every established drink correctly, and cannot place any of the three fast-growing brands.** Celsius leans towards the energy drinks and is never once matched to everyday caffeine — but the match is not stable enough to call settled. Alani Nu and C4 Energy give no usable answer at all.

That negative is the finding. It is also the more useful one: it says what kind of evidence would settle the question, and search data isn't it.

![Which group each brand looks like](figures/3_the_brands.png)

## How it works

One idea, three steps.

![How it works](figures/1_how_it_works.png)

| Step | Why | How |
|---|---|---|
| **1. Take the growth out** | A brand getting bigger every year has nothing to do with which months are busy. Measuring a child in June and January won't tell you whether they're taller in summer — they're growing. | Take logs, so a 20% rise counts the same whatever the size, then subtract a **13-month rolling median** — roughly "what this term looked like around that time". What's left is each month's distance from its own local normal. |
| **2. Find the typical month** | We want the typical January, not one particular January. | Group the leftovers by calendar month and take the **median** of each. Median rather than average, because one viral month would drag an average around. Those twelve numbers are the shape. |
| **3. Match the shapes** | Which group does this drink's year resemble? | **Correlate** the drink's twelve numbers against the average twelve numbers of each group. A term is always left out of its own group's average, so nothing is ever compared with itself. |

There is no model being fitted and nothing being predicted. It is a correlation between two sets of twelve numbers, and that is deliberate — the question is a resemblance question, so the simplest thing that measures resemblance is the right tool.

![The shape of each group's year](figures/2_the_shapes.png)

## Does it work?

Run it on terms whose answer we already know:

| Term | Matched to | |
|---|---|---|
| protein shake | drinkable fitness products | ✓ |
| coffee | everyday caffeine | ✓ |
| Monster Energy | mainstream energy | ✓ |
| Red Bull | mainstream energy | ✓ |
| Gatorade | sports and hydration | ✓ |
| starbucks | everyday caffeine | ✓ |

Six for six. So the method can tell these categories apart, and a failure on the brands will mean something.

## Two checks on whether a match is real

A single best match proves nothing on its own — something always comes first. Both checks ask the same question: *would a small change to the data, or to the method, change the answer?*

1. **Redraw the years.** Resample the calendar years at random, with replacement, 600 times, and see how often the same group still wins. Whole years rather than single months, so each January keeps the months around it. With five groups, guessing wins 20% of the time.
2. **Change the smoothing.** Redo step 1 with a 7, 9, 13, 17 and 21-month window and see whether the answer survives.

**Every established term passes both.** That is the benchmark the brands have to meet.

| Term | Match | Redraws won | Smoothing |
|---|---|---|---|
| protein shake | fitness drinks | 100% | stable |
| starbucks | everyday caffeine | 100% | stable |
| Red Bull | energy drinks | 88% | stable |
| Monster Energy | energy drinks | 89% | stable |
| Gatorade | sports drinks | 74% | stable |
| coffee | everyday caffeine | 50% | stable |

## The brands

| Brand | Looks most like | Correlation | Redraws won | Smoothing |
|---|---|---|---|---|
| Celsius | energy drinks | +0.89 | 59% | **flips** |
| Alani Nu | fitness drinks | +0.37 | 51% | **flips** |
| C4 Energy | sports drinks | +0.42 | 44% | **flips** |

All three fail the second check. Celsius matches energy drinks at the 7, 9 and 13-month windows and fitness drinks at 17 and 21. Alani Nu and C4 Energy move around just as much.

![Every term against every group](figures/4_every_term.png)

## Why the brands fail and the established terms don't

```
established terms   67-106 months of data; the biggest level move among them is 2.9x
                    -> all six stable across every smoothing window

Celsius     74 months, level moved 4.0x    -> flips
Alani Nu    64 months, level moved 5.3x    -> flips
C4 Energy   54 months, level moved 2.6x    -> flips
```

It is tempting to explain this with one number, and worth resisting, because the obvious candidates don't hold up:

| Candidate explanation | Why it fails |
|---|---|
| Short history | Gatorade has 67 months, fewer than Celsius, and is perfectly stable. |
| Large level move | C4 Energy moved 2.6×, less than Gatorade's 2.8×, and still flips. |
| A weak season relative to its own noise | Red Bull and Monster Energy score worse on that than any of the three brands, and are stable. |

No single statistic in this panel separates the stable terms from the unstable ones. What is true is the plain description: five of the six established terms have the full sample; the three brands have 54 to 74 months and were growing fast throughout; and the one established term inside that range is the exception that stops us claiming length is the cause.

So the likely mechanism — growth and season being hard to tell apart in a short, fast-rising series — stays a conjecture. **The finding does not depend on it.** The checks tell us the brand matches are unstable whatever the reason, and that is enough to stop us from using them.

## What can still be said

Two things survive every version of the analysis:

- **Celsius leans towards the energy drinks.** It wins at the three shorter windows, in 59% of year redraws, and its single strongest correlation (+0.89) is there.
- **Celsius is never matched to everyday caffeine at any window**, and correlates **−0.27** with that group.

So: somewhere between the energy drinks and the fitness drinks, and certainly not a coffee. **Alani Nu and C4 Energy give no usable answer.**

## What this means for the Celsius question

Management has framed Celsius as an everyday functional beverage rather than a gym product — an all-day occasion. Seasonality is one of the few outside measures of occasion, which is why it's worth asking at all.

What the data supports is narrow:

- The *everyday caffeine* reading has no support here. Celsius's year does not resemble coffee's, at any smoothing window, and the correlation is negative.
- The *energy drink* reading has weak support. It is the leading match but not a settled one.
- The *fitness product* reading cannot be ruled out. It wins at the longer windows.

What it does **not** support is a revenue revision in either direction. Search shape is not volume, seasonality is not growth, and a match that flips when you change a smoothing parameter is not a number to forecast off. The honest use of this repo is as a *prior* on which comparable set to benchmark Celsius against — energy drinks, not coffee — and as a demonstration that the occasion question needs channel or consumption data to answer, not search.

## Getting started

```bash
pip install -r requirements.txt
python scripts/run_all.py
```

The data is committed, so that works straight after cloning. `report.ipynb` is the same analysis as a notebook with every number recomputed live — open it and choose **Run All**.

```
├── report.ipynb              the write-up
├── data/raw/                 the Trends files and the term list
├── data/processed/           everything the scripts compute
├── figures/                  the four figures
├── results/                  the numbers, as plain text
├── scripts/                  01 fetch, 02 prepare, 03 analyse, 04 figures, run_all
└── src/bev_seasonality/
    ├── config.py             every setting in one place
    ├── data.py               loading and cleaning
    ├── model.py              shape, match, and the two checks
    └── plots.py              the figures
```

## What this doesn't show

- **Searching is not buying.** Nothing here proves search interest tracks sales. The test that would settle it — does quarterly search predict reported quarterly revenue for a few long-running comparables — hasn't been run.
- **Brand terms are short and were growing fast.** That is the whole result, and it is a limit, not a conclusion about the brands.
- **Groups are assigned by hand.** `data/raw/trends_terms.csv` records every assignment. Two groups are small, and the smallest — gym and supplements, with two terms — is why "gym" and "creatine" are matched to fitness drinks rather than to each other: leave-one-out on a two-term group means comparing each against a single other term.
- **Trends returns a sample**, so re-downloading won't reproduce these numbers exactly — only the committed files will.
- **The query matters.** Brands are looked up as Trends "topics" rather than typed words, because searching the plain word "Celsius" picks up the temperature unit and moves the peak from June to December. Red Bull as a typed word picks up the Formula One team.
- **Six of the 24 terms peak in April 2026**, which shouldn't happen when the numbers are shares of search. It doesn't touch the group comparison, but don't read the recent levels too closely.
