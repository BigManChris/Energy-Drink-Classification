# What Kind of Drink Is Celsius?

Every drink has a shape to its year — which months are busy, which are quiet. Protein powder spikes every January. Hot chocolate peaks in December. Iced coffee peaks in July.

So instead of arguing about how Celsius is positioned, you can just look at the shape of its year and ask which other drinks it resembles. This does that, for 27 search terms on Google Trends, 2018–2026.

**Celsius's year looks like an energy drink's year** — correlation +0.89 with the mainstream energy group, and *negative* with everyday caffeine. Alani Nu leans weakly towards the fitness drinks. Neither looks like coffee.

![Which group each brand looks like](figures/3_which_group.png)

## The idea

Get one shape per drink — twelve numbers, the typical January through the typical December — and then ask two questions of it:

1. **Which group's shape does this drink look like?**
2. **What is it that makes the groups different in the first place?**

![How it works](figures/1_how_it_works.png)

## Getting the shape

| What | Why | How |
|---|---|---|
| **Take the growth out** | A brand getting bigger every year has nothing to do with which months are busy. Measuring a child in June and January won't tell you if they're taller in summer — they're growing. | Take logs, so a 20% rise counts the same whatever the size, then subtract a **13-month rolling median** — roughly "what this term looked like around that time". What's left is each month's distance from its own local normal. |
| **Find the typical month** | We want the typical January, not one particular January. | Group the leftovers by calendar month and take the **median** of each. Median rather than average, because one viral month would drag an average around. Anything still sitting 2.5× off its own typical value is called a one-off and the twelve numbers are redone without it. |

Those twelve numbers are the shape. Everything below is a question about them.

## Question 1 — which group does each drink look like?

Correlate a drink's twelve numbers against the average twelve numbers of each group. A term is left out of its own group's average, so nothing is ever compared with itself.

**First, does it work?** Run it on terms whose answer we already know:

| Term | Matched to |
|---|---|
| protein shake | drinkable fitness products ✓ |
| coffee | everyday caffeine ✓ |
| Monster Energy | mainstream energy ✓ |
| Red Bull | mainstream energy ✓ |
| gym | fitness practice ✓ |

All correct. So it's worth running on the brands:

| Brand | Looks most like | Correlation | Still wins when the years are redrawn |
|---|---|---|---|
| Celsius | **mainstream energy** | +0.89 | 60% |
| Alani Nu | drinkable fitness products | +0.37 | 52% |
| C4 Energy | nothing stable | +0.42 | 39% |

With five groups, guessing would win 20% of the time.

**Celsius looks like an energy drink**, and it holds up.

**Alani Nu leans towards the fitness drinks.** This is the only brand-level support for the fitness story anywhere in the project, and it is weak: +0.37, on a year that is nearly flat to begin with, winning barely half the redraws. A lean, not a finding.

**C4 Energy settles on nothing** — which is its own answer, since it is the most explicitly gym-positioned energy drink in the panel.

## Question 2 — what makes the groups different?

Knowing Celsius looks like an energy drink is only useful if you know what an energy drink's year looks like. Two things separate the groups, and they come apart cleanly because they have different signatures:

- **Weather is smooth.** It slides in and out over months.
- **A New Year resolution is not.** It arrives on 1 January and is gone by February.

So fit each shape with waves that rise and fall once a year — which can draw any smooth weather pattern — **plus a switch that is only on in January**. The weather lands in the waves. Whatever January does that the waves can't explain lands on the switch.

Fitted with **Huber regression**, a line of best fit that quietly ignores one odd point rather than being dragged by it. That matters with only twelve points.

**Does the split work?** Checked on two terms we already know: "new year resolution" should be almost all switch, and comes out at **+224%**. "hot chocolate" should be almost all wave with no switch, and comes out with a huge wave and **−32%**. It does what it claims.

| Group | January switch | Range | Peaks in |
|---|---|---|---|
| **Drinkable fitness products** | **+14.9%** | +9.5 to +23.2 | June |
| Fitness practice (gym, creatine) | **+6.4%** | +2.4 to +11.2 | May |
| Fitness-positioned energy | +10.1% | −19.1 to +32.9 | May |
| Mainstream energy drinks | −0.9% | −9.2 to +5.9 | May |
| Sports and hydration drinks | −1.4% | −6.1 to +10.2 | July |
| Everyday caffeine | −4.0% | −8.6 to +2.6 | December |

The range comes from a **bootstrap**: redo everything 600 times, each time drawing the calendar years at random with replacement. Whole years rather than single months, so each January keeps the months around it.

![What separates them](figures/4_what_separates_them.png)

**Is the zero for energy drinks real?** A zero only means something if the method could have found something. Fitness drinks are the control, and all eight come out positive — coin-flip odds of about 1 in 256. The method can plainly see a January spike in a beverage, so the zero for energy drinks is a real absence rather than a blind spot.

**So the year doesn't split fitness from caffeine.** It splits things bought for **how you look** — which spike in January and peak again in June, the same person twice a year on the same project — from things bought for **refreshment**, which just follow the temperature. Celsius is in the second group.

![Every drink](figures/5_every_drink.png)

## Why shapes come first

The January switch is a single number. For a brand that grew several-fold inside the sample it is not a stable one — change how much smoothing you use and it changes sign:

```
Celsius    grew 4.0x   January switch ranges  -0.0% to  +9.1%   SIGN FLIPS
Alani Nu   grew 5.3x   January switch ranges  -8.6% to +13.6%   SIGN FLIPS
```

Twelve numbers hold still where one does not. That is the whole reason the shape comparison leads and the January split follows.

## Getting started

```bash
pip install -r requirements.txt
python scripts/run_all.py
```

The data is committed, so that works straight after cloning. `report.ipynb` is the same analysis as a notebook with every number recomputed live — open it and choose **Run All**.

```
├── report.ipynb              the write-up
├── data/raw/                 the Trends files and the term list
├── figures/                  the five figures
├── results/                  the numbers, as plain text
├── scripts/                  02 prepare, 03 analyse, 04 figures, run_all
└── src/bev_seasonality/
    ├── config.py             every setting in one place
    ├── data.py               loading and cleaning
    ├── model.py              the model, with each step explained
    └── plots.py              the figures
```

## What this doesn't show

- **Searching is not buying.** Nothing here proves search interest tracks sales. The test that would settle it — does quarterly search predict reported quarterly revenue for a few long-running comparables — hasn't been run.
- **The effects are small.** Even +15% in one month is about 1% of a year's volume. This is about the *shape* of demand, not its size or growth.
- **Brand terms are short.** Celsius has six usable Januaries, Alani Nu five. Treat anything brand-level as a question for sales data, not an answer.
- **Trends returns a sample**, so re-downloading won't reproduce these numbers exactly — only the committed files will.
- **The query matters.** Brands are looked up as Trends "topics" rather than typed words, because searching the plain word "Celsius" picks up the temperature unit and moves the peak from June to December.
- **Eight of 27 terms peak in April 2026**, which shouldn't happen when the numbers are shares of search. It's an April, so it doesn't touch the January result, but don't read the recent levels too closely.
