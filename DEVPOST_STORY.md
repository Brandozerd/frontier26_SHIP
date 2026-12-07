## Inspiration
I was barely getting any sleep. My schedule is tight on school days and loose on weekends, so my body never knew when it was supposed to sleep. "Just go to bed earlier" didn't work for me, so I built something that figures out when my body is actually ready.

About **three in four US high schoolers sleep less than 8 hours** on school nights ([CDC YRBS, 2025](https://www.cdc.gov/yrbs/youth-health-in-focus/sleep.html)). Teen body clocks run late while school starts early, so an early bedtime after a late weekend can land before your body is ready to sleep. Sleep apps track what already happened. None of them tell you when your body will actually be ready *tonight*.

## What it does
Type a week of sleep the way you'd text a friend. Twin replays it through a published model of the human body clock and shows:

- **Tonight's bedtime**: early enough for the sleep you need, but never before your body's sleep window opens
- **Your watch vs. your body**: where your body clock really sits ("your body lives in Denver")
- **Sleep debt and weekend jet lag**
- **Tomorrow, hour by hour**: when you'll be sharpest and when the dip hits
- **Exam mode**: name the day and hour, and Twin plans the nights before
- **Trip mode**: search a city or tap it on a 3D globe. Twin estimates how many days your body clock needs after the flight, with and without a plan: shift sleep an hour a day before you go, then get light at the right hours when you land. I travel to hackathons, so I built it for that
- **A seven night reset**: morning light, dim evenings, bedtime 15 minutes earlier a night
- **An AI coach** that explains it in plain English, and an **AI reader** for messy logs ("up till one-ish, slept in till half ten"). Twin shows what the AI read, so you can check it
- **Share** a card of where your body lives, or overlay a friend's week on yours

## How we built it
### The body clock
Twin uses the Skeldon et al. (2023) model of the circadian clock and sleep pressure, from the open-source `circadian` package. It burns in two weeks of your average schedule, then replays your logged nights hour by hour.

### The sleep window
Your body is usually ready to sleep about 2 hours after melatonin starts, as measured in teens and young adults (Crowley 2014, Sletten 2010). Tonight's bedtime is early enough for the sleep you need before your alarm, but never before that window opens. It also uses how long *you* usually take to fall asleep.

### Trip mode
The same model runs your body clock day by day on the destination's time. It uses a body-clock period of 24.2 hours, the human average (Czeisler 1999), which is why flying west is easier. The plan times light around your body's lowest temperature point, the standard jet lag approach (Eastman & Burgess 2009). Time zones come from each city's real zone for today's date, so daylight saving time counts. It is a model estimate, not tested on real travellers, and the app shows a common rule of thumb next to it. For trips 9 or more hours east, the model can't settle within two weeks, so the app says to use the rule of thumb.

### The AI
Free open models (Google Gemma 4) through OpenRouter read logs too messy for the rule-based parser and write the coach note from the model's numbers. If the AI is unavailable, Twin falls back to its own reader and coach, so it never breaks.

### The stack
Python and FastAPI on Vercel; plain HTML, CSS and JavaScript with hand-drawn SVG clocks and charts. 47 automated tests and a validation script anyone can rerun.

### Tried by real students
Four students, me included, used Twin for about a week each. All four said it helped them sleep. This is a small, informal trial: it is what they told me, not a measured result, and it is not proof that Twin works for everyone.

### Checked against real data
I replayed 476 nights of open Fitbit data (Fitabase, Zenodo 53894). Twin predicted when people fell asleep to within 5.6 minutes on average. The raw model was 29.7 minutes off, and a plain "your own average" was 5.8. That's a tie, not a win, and the page says so. What the model adds is what an average can't do: where your body clock sits, and what morning light, a gentler bedtime or an exam on Thursday would change. Those answers are labelled as model estimates.

Then I held it out: scored on two separate halves of the people, Twin was 5.9 vs 6.1 minutes and 4.9 vs 4.9. Still a tie. Twin's bedtime rule (not before your sleep window) and its alertness and exam estimates could not be checked on this data, so they are untested.

**Twin has not been tested on teens or college students yet.** The open data was adults. The melatonin timing is from studies of teens and young adults, but Twin's own predictions are unchecked on students.

## Challenges we ran into
- **The stock model put sleep about two hours late**, which would have told students to stay up later. I recalibrated it against published melatonin data.
- **My first fall-asleep prediction lost to a plain average.** Its "extra wait for going to bed early" was ten times what wearables saw. I removed it and showed the result openly.
- **Free AI models have small quotas and sometimes reply empty.** I built fallbacks between models and to the rule-based coach, and saved notes so repeat visits cost nothing.

## Accomplishments that we're proud of
- It's complete and live, and honest about what it can and can't do.
- It's validated on real data, with the results shown openly, including where it doesn't win.
- It works without accounts or wearables, on any phone, for free.

## What we learned
I learned how to bring open data into an AI project: I tested Twin's predictions against 476 nights of real Fitbit data, and connected free AI models to read messy sleep logs and explain the results. I also learned that testing on real data matters. My first idea looked smart but lost to a simple average, so I changed it.

## What's next for Twin (Wellness)
- A bigger, measured test with students: log real fall-asleep times before and after, and compare against a plain personal average, with high school and college students.
- Validate on teen and college student data. The open data I found was adult.
- Measure light with a phone sensor instead of estimating it.
- Twin is a wellness tool, not medical advice. It's for ages 13+, with no accounts and no database; your history stays in your browser.
