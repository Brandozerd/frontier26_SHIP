# Devpost submission draft: Twin

Copy each section into the matching Devpost field. Edit anything into your own words; the "Inspiration" part
especially should be yours. Fill in the [brackets].

---

## Project title
Twin

## Short description (tagline)
Type your week of sleep like you'd text a friend. Twin models your body clock and tells you when to go to bed tonight.

## Track
SHIP (Buildathon)

## Links
- Live demo: https://frontier26-ship.vercel.app
- Source code: https://github.com/brandozerd/frontier26_SHIP
- Demo video: [upload demo/twin-demo.mp4 to YouTube or Vimeo, unlisted, and paste the link] The narration is an AI voice (Kokoro text-to-speech, run locally).

---

## Inspiration
[In your own words, 2 or 3 sentences: why you built this. For example: early school alarms, late weekends,
being told "just go to bed earlier" and lying awake anyway.]

## The problem
About three in four US high schoolers sleep less than 8 hours on school nights (CDC YRBS, 2025). Teen body
clocks run late while school starts early. "Go to bed earlier" often fails, because after a late weekend an early
bedtime can fall before your body is ready to sleep. Sleep apps track what already happened. They don't tell you
when your body will actually be ready tonight, or what a change would do.

## What it does
Type a week of sleep in plain words. Twin replays it through a published model of the human body clock and shows:

- **Tonight's bedtime**: early enough for the sleep you need, never before your body's sleep window opens.
- **Your watch vs. your body**: where your body clock really sits ("your body lives in Denver").
- **Sleep debt and weekend jet lag** over the week.
- **Tomorrow, hour by hour**: when you'll be sharpest and when the dip hits.
- **Exam mode**: name the day and hour, and Twin plans the nights before.
- **Trip mode**: search a city or tap it on a 3D globe; Twin estimates days to adjust to the new time zone, with and without a plan of shifted sleep and timed light. A model estimate, not tested on travellers.
- **A seven night reset**: morning light, dim evenings, bedtime 15 minutes earlier a night, never before your
  body is ready.
- **An AI coach** that explains it all in plain English, and an AI reader for messy logs ("up till one-ish, slept
  in till half ten"). Twin shows what the AI read, so you can check it.
- **Share**: a card of where your body lives, or a link that lays a friend's week over yours.

## How I built it
- **Body clock model:** the Skeldon et al. (2023) model of the circadian clock and sleep pressure, from the
  open-source `circadian` package, recalibrated so melatonin onset lands about 2 hours before sleep, as measured
  in teens and young adults (Crowley 2014, Sletten 2010).
- **Backend:** Python and FastAPI on Vercel. A rule-based parser reads most logs; tests cover 17 real-world
  phrasings.
- **AI:** free open models through OpenRouter (Google Gemma 4), used for two jobs: reading logs too messy for the
  rules, and writing the coach note from the model's numbers. If the AI is unavailable, Twin falls back to the
  rule-based reader and coach, so it never breaks.
- **Frontend:** plain HTML, CSS and JavaScript with hand-drawn SVG clocks and charts. Reduced-motion support.
- **Testing:** 44 automated tests, a design lint, and a validation script anyone can rerun.

## Checked against real data
I replayed 476 nights of open Fitbit data (Fitabase, Zenodo 53894) to test how well Twin predicts when you fall
asleep:

| Method | Mean error |
|---|---|
| Raw model, first version | 29.7 min |
| Bedtime + 15 minutes | 10.4 min |
| Your own average so far | 5.8 min |
| **Twin now** | **5.6 min** |

That is a tie with your own average, not a win, and the page says so. The test also showed the model's "extra
wait for going to bed early" was ten times what wearables saw, so I removed it. What the model adds is the part an
average can't do: where your body clock sits, and what morning light, a gentler bedtime or an exam on Thursday
would change. Those answers are labelled as model estimates.

## Challenges I ran into
- The stock model put sleep about two hours late, which would have told students to stay up later. I recalibrated
  it against published melatonin data.
- My first fall-asleep prediction looked smart but lost to a plain average on real data. I dropped it and said so.
- Free AI models have small quotas and sometimes reply empty, so I built fallbacks between models and to the
  rule-based coach, and saved notes so repeat visits cost nothing.

## Accomplishments I'm proud of
- It's complete and live, and it's honest about what it can and can't do.
- It's validated on real data, with the results shown openly.

## What I learned
[In your own words.]

## What's next
- A bigger, measured test with students: real fall-asleep times before and after, compared with a plain personal average, with high school and college students.
- Validate on teen and college student data. The open data I found was adult. Held out by person, Twin still ties a plain average (5.9 vs 6.1 and 4.9 vs 4.9 min); its bedtime rule, alertness and exam estimates are untested, and nothing is yet tested on teens or college students.
- Let users report light from a phone sensor instead of estimating it.

## Intended impact
Twin is free, needs no account or wearable, and runs on any phone. In real trials, earlier bedtimes plus morning
light moved teens' body clocks about 0.6 hours earlier in two weeks (Crowley 2022). Twin turns that kind of plan
into tonight's bedtime for your own week. In a small informal trial, four students (me included) used Twin for
about a week each, and all four said it helped them sleep. That is self-reported, not measured; a bigger, measured
test is the next step.

## Privacy and safety
For ages 13 and up, with a parent notice for under 18s. No accounts and no database. Your history stays in your
browser. When the AI is on, the twin's numbers go to a free AI model through OpenRouter, and a typed log goes there
only if Twin's own reader can't parse it; the page says free models may keep what they receive. Twin is a wellness
tool, not medical advice.

## Team
[Your name]: solo. Design, model calibration, backend, frontend, validation and video.

## Tools and technologies
- **Languages and frameworks:** Python, FastAPI, NumPy, HTML, CSS, JavaScript (no framework), SVG
- **Science:** `circadian` package (Arcascope), Skeldon et al. 2023 model
- **AI models:** Google Gemma 4 31B and 26B (free, via OpenRouter); OpenRouter's free router as backup
- **AI tools:** Claude Code (Anthropic) helped design and write the project
- **Data:** Fitabase Fitbit dataset (Zenodo 53894, CC BY 4.0); CDC YRBS sleep statistics
- **Hosting:** Vercel
- **Testing:** pytest, Playwright
