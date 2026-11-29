# Does an Energy Drink Have a New Year Bump?

Gym memberships spike in January. So do protein powder and creatine. If energy drinks are really a fitness product — and Celsius Holdings says CELSIUS is "built around fitness and daily routine" — their January should spike too.

This checks whether it does, using monthly US Google Trends interest for 27 drinks and fitness products, 2018–2026.

**It does not.** Drinkable fitness products are **15% busier in January** than the rest of their year predicts. Energy drinks are **1% quieter**, which is indistinguishable from nothing.

![The answer](figures/3_new_year_bump.png)

## The one idea behind the whole thing

Two different things can make a drink busy in some months and quiet in others, and they look different:

- **Weather** is *smooth*. It slides in and out over months. Iced coffee doesn't jump on 1 June — it climbs through spring.
- **A New Year resolution** is *not smooth*. It arrives on 1 January and is gone by February.

So if you fit a drink's year with a smooth curve **plus** a switch that is only on in January, the weather lands in the curve and the resolution lands in the switch. The size of that switch is the number this project is about.

![How it works](figures/1_how_it_works.png)

## What each step does, in plain terms

| Step | What it does | The model, and why that one |
|---|---|---|
| **Remove growth** | A brand can be getting bigger each year, which has nothing to do with which months are busy. | Take logs, then subtract a **13-month rolling median** — roughly "what this term looked like around that time". Logs turn "grew 20%" into a fixed distance whatever the size. A median rather than an average so one freak month doesn't drag the line. |
| **Find the typical month** | We want the typical January, the typical February, and so on. | Group the leftovers by calendar month and take the **median** of each. Again the median, because one viral month would pull an average around. Anything still sitting 2.5× off its own typical value is called a one-off and the twelve numbers are redone without it. |
| **Split weather from ritual** | Separate the smooth part of the year from the bit that only happens in January. | Fit those twelve numbers with **sine and cosine waves plus a January switch**. Waves can draw any smooth yearly cycle, so the weather goes there; whatever January does that the waves can't explain goes on the switch. Fitted with **Huber regression** — a line of best fit that quietly ignores one odd point instead of being dragged by it, which matters when you only have twelve. |
| **Say how sure we are** | A number with no error bar isn't a result. | **Bootstrap**: redo everything 600 times, each time picking the calendar years at random with replacement. Whole years, not single months, so each January keeps the months around it. The spread of the 600 answers is the range. |

## The results

| Group | New Year bump | Range | Peaks in |
|---|---|---|---|
| **Drinkable fitness products** | **+14.9%** | +9.5 to +23.2 | June |
| Fitness practice (gym, creatine) | **+6.4%** | +2.4 to +11.2 | May |
| Fitness-positioned energy | +10.1% | −19.1 to +32.9 | May |
| Mainstream energy drinks | −0.9% | −9.2 to +5.9 | May |
| Sports and hydration drinks | −1.4% | −6.1 to +10.2 | July |
| Everyday caffeine | −4.0% | −8.6 to +2.6 | December |

**The zero for energy drinks means something, because of the control.** A zero is only interesting if the model could have found something. All eight drinkable fitness terms come out positive — coin-flip odds of that are 0.004 — so the model clearly *can* see a New Year effect in a beverage. It just isn't there for energy drinks.

**The fitness-positioned energy number looks promising and isn't.** Its range runs from −19 to +33, which is another way of saying we don't know. Celsius and Alani Nu both grew several-fold inside the sample, and when a series is growing that fast the model can't tell growth from seasonality in January: change how much smoothing you use and the answer changes sign. Both are reported and neither is quoted. For comparison, "protein shake" stays positive whatever smoothing you pick.

**What the year actually splits on isn't fitness versus caffeine.** It's products bought for how you look, which spike in January and peak again in June — the same person, twice a year, on the same project — against products bought for refreshment, which follow the temperature. Celsius sits with refreshment, peaking in June.

![Where each drink sits](figures/4_weather_vs_new_year.png)

## Getting an answer for the brands anyway

The January switch is one number estimated from six Januaries, which is why it won't hold still for Celsius and Alani Nu. But a brand has **twelve** numbers, not one — the whole shape of its year. Asking *which group's shape does this brand look like* is a much easier question, and it does have an answer.

It is checked on terms whose answer we already know, and it gets them right: protein shake matches the fitness drinks, coffee matches everyday caffeine, Monster and Red Bull match the energy drinks. Then on the brands:

| Brand | Looks most like | Still wins when the years are redrawn |
|---|---|---|
| Celsius | **energy drinks** (+0.89) | 60% |
| Alani Nu | fitness drinks (+0.37) | 52% |
| C4 Energy | nothing stable | 39% |

With five groups, guessing would win 20% of the time.

![Which group each brand looks like](figures/6_which_group.png)

**Celsius looks like an energy drink, and that holds up.** Its correlation with the energy group is +0.89 and with everyday caffeine it is *negative*.

**Alani Nu leans towards the fitness drinks** — the one piece of brand-level support for the fitness story anywhere in this project. But its correlation is only +0.37, its year is nearly flat to begin with, and it wins barely half the redraws. A lean, not a finding.

**C4 Energy settles on nothing**, which is its own kind of answer: the most explicitly gym-positioned energy drink in the panel has no recognisable fitness calendar.

## Getting started

```bash
pip install -r requirements.txt
python scripts/run_all.py
```

The data is committed, so that works straight after cloning. `report.ipynb` is the same analysis as a notebook, with every number recomputed live — open it and choose **Run All**.

```
├── report.ipynb              the write-up
├── data/raw/                 the Trends files and the term list
├── figures/                  the six figures
├── results/                  the numbers, as plain text
├── scripts/                  02 prepare, 03 analyse, 04 figures, run_all
└── src/bev_seasonality/
    ├── config.py             every setting in one place
    ├── data.py               loading and cleaning
    ├── model.py              the model, with each step explained
    └── plots.py              the figures
```

## Does the model actually work?

It is checked on two terms whose answer we already know. "new year resolution" is a pure ritual and should be nearly all switch. "hot chocolate" is a pure winter drink and should be nearly all wave, with a switch near zero. That is what comes out — +224% against −32% on the switch — and it is printed at the top of `results/02_the_result.txt`. If it didn't, nothing else would be worth reading.

## What this doesn't show

- **Searching is not buying.** Nothing here proves search interest tracks sales. The test that would settle it is whether quarterly search predicts reported quarterly revenue for a few long-running comparables, and it hasn't been run.
- **The effects are small.** Even +15% in one month is about 1% of a year's volume. This is a finding about the *shape* of demand, not its size or growth.
- **Brand terms are short.** Celsius has six usable Januaries, Alani Nu five. Treat anything brand-level as a question for sales data, not an answer.
- **Trends gives a sample**, so re-running the download won't reproduce these numbers exactly — only the committed files will.
- **The query matters.** Brands are looked up as Trends "topics" rather than typed words, because searching the plain word "Celsius" picks up the temperature unit and moves the brand's peak from June to December.
- **Eight of 27 terms peak in April 2026**, which shouldn't happen when the numbers are shares of search. It's an April, so it doesn't touch the January result, but the recent levels shouldn't be read too closely.
