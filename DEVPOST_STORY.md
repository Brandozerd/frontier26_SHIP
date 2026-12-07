## Inspiration

[Write this part yourself, 2 or 3 sentences. Why did you build Twin? For example: early alarms, late weekends,
being told "just go to bed earlier" and then lying awake anyway.]

## The problem

About **three in four US high schoolers sleep less than 8 hours** on school nights ([CDC YRBS, 2025](https://www.cdc.gov/yrbs/youth-health-in-focus/sleep.html)). Teen body clocks run late while school starts early, so "go to bed earlier" often fails: after a late weekend, an early bedtime can land before your body is ready to sleep. Sleep apps track what already happened. None of them tell you when your body will actually be ready *tonight*, or what a change would do.

## What it does

Type a week of sleep the way you'd text a friend. Twin replays it through a published model of the human body clock and shows:

- **Tonight's bedtime**: early enough for the sleep you need, but never before your body's sleep window opens
- **Your watch vs. your body**: where your body clock really sits ("your body lives in Denver")
- **Sleep debt and weekend jet lag**
- **Tomorrow, hour by hour**: when you'll be sharpest and when the dip hits
- **Exam mode**: name the day and hour, and Twin plans the nights before
- **A seven night reset**: morning light, dim evenings, bedtime 15 minutes earlier a night
- **An AI coach** that explains it in plain English, and an **AI reader** for messy logs ("up till one-ish, slept in till half ten"). Twin shows what the AI read, so you can check it
- **Share** a card of where your body lives, or overlay a friend's week on yours

## How I built it

**The body clock.** Twin uses the Skeldon et al. (2023) model of the circadian clock and sleep pressure, from the open-source `circadian` package. It burns in two weeks of your average schedule, then replays your logged nights hour by hour.

**The sleep window.** Measured melatonin onset (DLMO) comes about 2 hours before sleep in teens and young adults (Crowley 2014, Sletten 2010), so:

$$t_{\text{window}} = t_{\text{DLMO}} + 2\,\text{h}$$

**Tonight's bedtime** is the later of "early enough for your sleep" and "not before your window", where \\( \ell \\) is how long *you* usually take to fall asleep (the median of your check-ins):

$$t_{\text{bed}} = \max\big(t_{\text{alarm}} - \text{need} - \ell,\;\; t_{\text{window}} - \ell\big)$$

rounded up to the quarter hour.

**Alertness** is the model's own quantity: how far sleep pressure is below the threshold for falling asleep, scaled so a well-rested regular sleeper at their best scores 100 and the edge of sleep scores 0.

**The AI.** Free open models (Google Gemma 4) through OpenRouter do two jobs: reading logs too messy for the rule-based parser, and writing the coach note from the model's numbers. If the AI is unavailable, Twin falls back to its rule-based reader and coach, so it never breaks.

**The stack.** Python and FastAPI on Vercel. Plain HTML, CSS and JavaScript with hand-drawn SVG clocks and charts. 44 automated tests, a design lint, and a validation script anyone can rerun.

## Checked against real data

I replayed **476 nights** of open Fitbit data (Fitabase, Zenodo 53894) to test how well Twin predicts when you fall asleep:

| Method | Mean error |
|---|---|
| Raw model, first version | 29.7 min |
| Bedtime + 15 minutes | 10.4 min |
| Your own average so far | 5.8 min |
| **Twin now** | **5.6 min** |

That's a **tie** with your own average, not a win, and the page says so. What the model adds is the part an average can't do: where your body clock sits, and what morning light, a gentler bedtime or an exam on Thursday would change. Those answers are labelled as model estimates.

## Challenges I ran into

- **The stock model put sleep about two hours late**, which would have told students to stay up later. I recalibrated it against published melatonin data.
- **My first fall-asleep prediction lost to a plain average.** Its "extra wait for going to bed early" was ten times what the wearables saw. I removed it and showed the result openly.
- **Free AI models have small quotas and sometimes reply empty.** I built fallbacks between models and to the rule-based coach, and saved notes so repeat visits cost nothing.

## Accomplishments I'm proud of

- It's complete and live, and honest about what it can and can't do.
- It's validated on real data, with the results shown openly, including where it doesn't win.

## What I learned

[Write this part yourself. For example: what surprised you about the science, about testing your own idea on real data, or about building with AI.]

## What's next

- Test with real students: does Twin change when they actually fall asleep?
- Validate on teen data. The open data I found was adult.
- Measure light with a phone sensor instead of estimating it.

## Privacy

For ages 13 and up, with a parent notice for under 18s. No accounts and no database; your history stays in your browser. When the AI is on, the twin's numbers go to a free AI model through OpenRouter, and the page says so. Twin is a wellness tool, not medical advice.
