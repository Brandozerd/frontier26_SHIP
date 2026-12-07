# Twin

**Your body clock, built from your week.** Live demo: https://frontier26-ship.vercel.app

Demo video (115 s pitch: problem, demo incl. trip mode, what is next; AI voice by Kokoro, sound by earshot, both run locally): [`demo/twin-demo.mp4`](demo/twin-demo.mp4). A silent cut is in [`demo/twin-demo-silent.mp4`](demo/twin-demo-silent.mp4).

Type a week of sleep in plain words ("tuesday midnight-ish to 6, alarm"). Twin replays it through a published
model of the human body clock and tells you:

- **Tonight's bedtime**: early enough for the sleep you need, but not before your body's sleep window opens.
- **Your sleep debt** over the last week, against the sleep you say you need.
- **Weekend jet lag**: how far your weekend sleep drifts from school nights.
- **When your body's evening starts** (melatonin onset) and its low point, drawn on a 24 hour dial.
- **Where your body lives**: your watch and your body's clock side by side ("It lives in Denver").
- **Tomorrow, hour by hour**: how alert you'll be, when you're sharpest and when the afternoon dip hits.
- **Exam mode**: name the day and hour; Twin plans the nights before so you're sharp then, scored against
  carrying on as you are.
- **Trip mode**: search a city or tap it on a 3D globe; Twin runs your body clock on the new time zone and estimates days to adjust, just flying vs a plan (an hour a day of shifted sleep before you go, light timed to your body-temperature low when you land). Uses a 24.2 h clock period (Czeisler 1999) and each city's real time zone. A model estimate, not tested on travellers.
- **A seven night reset**, a sleep calendar, your pattern over two weeks, and a morning check-in that teaches
  Twin how long *you* take to fall asleep.
- **Share**: a card of where your body lives and tonight's bedtime, or a link that lays a friend's week over yours.
  The week travels inside the link; nothing is uploaded.

## The problem

Students with early school mornings and late weekends are told "just go to bed earlier". But your body clock
moves with your schedule. After a late weekend, an early bedtime can fall before your body is ready, and an alarm close to
your body's low point feels rough even after a full night. Sleep apps track what happened. Twin models *why*,
and what happens if you change it tonight.

## Who it's for, and the impact it could have

About three in four US high schoolers sleep less than 8 hours on school nights. In 2025 only about 1 in 4 got
8 or more, with no change since 2023 ([CDC YRBS](https://www.cdc.gov/yrbs/youth-health-in-focus/sleep.html)), and
in 2021 state rates of short sleep ran from 71% to 84%
([CDC FastStats](https://www.cdc.gov/sleep/data-research/facts-stats/high-school-students-sleep-facts-and-stats.html)).
Teen body clocks run late while school starts early, so "go to bed earlier" often fails.

Twin is free, needs no account or wearable, and runs on any phone. It turns one typed week into a bedtime that fits
both your body clock and your alarm, and a seven night plan to move earlier. In real trials, earlier bedtimes plus
morning light moved teens' body clocks about 0.6 hours earlier in two weeks (Crowley 2022). In a small informal trial,
four students (the author included) used Twin for about a week each and all four said it helped them sleep. That is
self-reported, not measured; a bigger, measured test is the next step.

## How it works

1. **Parse.** `twin.py` reads free-text logs: days, 12 or 24 hour times, "midnight", "same as monday",
   bedtimes without am/pm (a bedtime of "11" means 11 pm, "12:30" means after midnight). If a log is too messy
   for those rules ("up till one-ish, slept in till half ten"), an open AI model reads it and Twin shows what it
   read, so you can check it before trusting the answer.
2. **Simulate.** `engine.py` runs the Skeldon et al. (2023) model of the circadian clock and sleep pressure,
   from the open-source [`circadian`](https://github.com/Arcascope/circadian) package. It burns in two weeks of
   your average schedule, then replays your logged nights hour by hour, with sleep forced to match your log.
3. **Find the window.** The model's melatonin onset plus the 2 hour gap measured in teens and young adults gives
   your sleep window. Tonight's bedtime is the one that gets your sleep before the alarm without starting before it.
4. **Explain.** An open AI model turns the twin's numbers into a short plain-English note, told to use only the
   model's numbers. Without it, a rule-based coach writes the note.

The model was calibrated so a regular 11 pm to 7 am sleeper falls asleep before midnight; the stock settings put
sleep about two hours late, which would have told students to stay up later.

**Stack:** Python, FastAPI, NumPy, the `circadian` package; plain HTML, CSS and JavaScript with an SVG dial.
Hosted free on Vercel. Tests: `python -m pytest tests`.

## Limits, honestly, and what Twin does about them

- **Light is estimated, not measured.** Twin assumes bright days and dim evenings. *Fix:* the morning check-in asks
  whether you got outside within an hour of waking, and that light goes into the model for that day.
- **A textbook model is not your body.** *Fix:* when you say when you actually fell asleep, Twin learns how long
  you usually take (the median of your check-ins) and predicts from that. It also shows how far its guesses were off.
- **A plan can ask for the impossible.** Bedtime = alarm minus the sleep you need is often earlier than your body
  is ready. *Fix:* the seven night reset moves bedtime 15 minutes a night at most, and never before that night's
  sleep window (about 2 hours after melatonin onset, which the model moves with the light you get). If that doesn't
  reach your goal in a week, it says so and stops short instead of pretending.
- **Typed logs have no dates.** Twin dates them ending last night and says which dates it used; any night can be
  removed from the calendar.
- **Nights live in one browser.** Twin keeps no copy on its server. *Fix:* save a backup file and restore it elsewhere.
- **One week is not much.** Confidence is shown as low under ten nights.
- **Privacy and age.** Twin is for ages 13 and up; building your own twin asks you to confirm that, and that a
  parent or guardian knows if you're under 18. Your log is sent to Twin's server to run the model and is not kept:
  no accounts, no database, no logging of request bodies (Vercel records that a request happened, not its content).
  History and check-ins stay in your browser. A friend link carries the week after the `#` in the URL, which
  browsers do not send to servers. When the AI is on, the twin's numbers go to a free AI model through OpenRouter to
  write the coach note, and a typed log goes there only if Twin's own reader can't parse it; free models may keep
  what they receive, and the Privacy section says so. Twin stops opening it after 7 days, but the week is encoded in the link itself (not encrypted), so anyone who keeps it could still decode it. The page has a Privacy section.
- Twin is a wellness tool, not medical advice.

## Checked against research and real data

Research notes and the full report are in `research_notes/` and `reports/Sleep timing data and benchmarks.md`.

**Melatonin timing (published studies).** Measured melatonin onset comes about 2 hours before sleep in older
teens and young adults: 1.85 to 1.98 h (Sletten 2010), 2.05 to 2.17 h at ages 15 to 18+ (Crowley 2014). Twin's
first version put it 3 to 4 hours before sleep, so the readout was recalibrated (`engine.CBT_TO_DLMO`). A regular
11 pm sleeper now gets 9 pm, 2 hours before sleep.

**The reset (published studies).** The model says a perfectly followed week moves the clock about 1.8 hours earlier.
Real teen trials measured less: 0.6 h over two weeks of earlier bedtimes plus weekend morning light (Crowley 2022),
up to 1.0 h after a weekend of bright morning light (Misiunaite 2020). The page shows that next to the model's number.

**Falling asleep (open data).** `validate/fitbit.py` replays the open Fitabase Fitbit data (Zenodo 53894, CC BY 4.0;
784 nights, 22 adults). For each of 476 nights with 3+ nights before it, Twin predicts when sleep comes:

| Mean error, minutes | All 476 nights | Usual bedtime (371) | Earlier than usual (105) |
|---|---|---|---|
| Raw model (first version) | 29.7 | | |
| Bedtime + 15 minutes | 10.4 | 10.2 | 11.2 |
| Bedtime + your own average so far | 5.8 | 5.1 | 7.9 |
| Your usual + the model's extra wait for an earlier bed (removed) | 11.1 | 4.9 | 33.1 |
| **Twin now: your own usual (the median)** | **5.6** | **4.9** | **8.1** |

What it showed, plainly:

- **The model is bad at minutes-to-fall-asleep.** Alone it was 30 minutes off. Its extra wait for going to bed
  earlier than usual (about 30 minutes) was ten times what the wearables saw (about 3), and fitted person by person
  its best weight was zero. So Twin dropped it. A Fitbit can't see time lying awake before you go still, so this
  doesn't prove the model wrong, but Twin no longer claims what the data can't back.
- **Your own record is the best predictor**, and Twin uses its median rather than its mean, so one bad night doesn't
  drag it. Overall that is 5.6 minutes off against 5.8 for the plain average: a tie, not a win.
- **What the model is still for:** where your body clock sits (melatonin onset, calibrated to published data), how
  light and a schedule move it, and alertness. Your average can only repeat last week; it can't say what a week of
  morning light, a gentler bedtime or an exam on Thursday would do. Those answers are model estimates and say so.

**Held-out check (`validate/heldout.py`).** The rules above were chosen on all the data, so I re-scored them on two fixed halves of the people, each alone: Twin 5.9 vs own average 6.1 minutes, and 4.9 vs 4.9. Across people, Twin's edge is -0.5 to +0.1 minutes (95% interval): still a tie, now measured honestly. I also tested tonight's bedtime rule (don't go to bed before your sleep window opens): only 6 nights had a window the model could place, too few to say anything, so that rule is **untested on real data**. The alertness curve and exam plans are untested too: this data has no alertness or test scores.

**Not yet tested on teens or college students.** All the open nightly data I found is from adults. The melatonin timing comes from studies of teens and young adults, but Twin's predictions themselves have not been checked on high school or college students.

**Alertness.** The model falls asleep when sleep pressure crosses a threshold set by the body clock. Twin's
alertness score is how far below that threshold you are, scaled so a well-rested regular sleeper at their best is
100 and the edge of sleep is 0. It is the model's own quantity, not a separate guess, and it has not been checked
against measured alertness or test scores.

## AI tools and APIs used

- **Claude Code** (Anthropic) helped design and write this project.
- **AI coach and reader (OpenRouter, free models):** `coach.py` sends the twin's numbers to a free open
  model (Google Gemma 4 31B, then Gemma 4 26B, then OpenRouter's free router) to write the coach note, and sends a typed
  log there only when the rule-based reader can't parse it. Twin then shows what the AI read so you can check it.
  If the key is missing or the free quota runs out, Twin falls back to the rule-based coach and reader. Set
  `OPENROUTER_API_KEY` to switch it on. Free models have a small daily quota, so a coach note is saved in your
  browser and reused, and the sample week's note was written once by the same model and saved
  (`web/sample-coach.json`), so trying the sample spends none.
- **APIs and data:** the `circadian` package (Arcascope), the Skeldon 2023 model, and the open Fitabase Fitbit
  data (Zenodo 53894). Twin stores no user data.

## Run it locally

```bash
pip install -r requirements.txt
uvicorn api:app --reload
```

Then open http://localhost:8000.
