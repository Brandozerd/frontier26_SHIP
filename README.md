# Twin

**Your body clock, built from your week.** Live demo: https://frontier26-ship.vercel.app

Type a week of sleep in plain words ("tuesday midnight-ish to 6, alarm"). Twin replays it through a published
model of the human body clock and tells you:

- **When sleep will actually come tonight**, and how long you'd lie awake if you went to bed earlier.
- **Your sleep debt** over the last week, against the sleep you say you need.
- **Weekend jet lag**: how far your weekend sleep drifts from school nights.
- **When your body's evening starts** (melatonin onset) and its low point, drawn on a 24 hour dial.
- **Where your body lives**: your watch and your body's clock side by side ("It lives in Denver").
- **Tomorrow, hour by hour**: how alert you'll be, when you're sharpest and when the afternoon dip hits.
- **Exam mode**: name the day and hour; Twin plans the nights before so you're sharp then, scored against
  carrying on as you are.
- **A seven night reset**, a sleep calendar, your pattern over two weeks, and a morning check-in that teaches
  Twin how long *you* take to fall asleep.
- **Share**: a card of where your body lives and tonight's bedtime, or a link that lays a friend's week over yours.
  The week travels inside the link; nothing is uploaded.

## The problem

Students with early school mornings and late weekends are told "just go to bed earlier". But your body clock
moves with your schedule. After a late weekend, an early bedtime often means lying awake, and an alarm close to
your body's low point feels rough even after a full night. Sleep apps track what happened. Twin models *why*,
and what happens if you change it tonight.

## How it works

1. **Parse.** `twin.py` reads free-text logs: days, 12 or 24 hour times, "midnight", "same as monday",
   bedtimes without am/pm (a bedtime of "11" means 11 pm, "12:30" means after midnight).
2. **Simulate.** `engine.py` runs the Skeldon et al. (2023) model of the circadian clock and sleep pressure,
   from the open-source [`circadian`](https://github.com/Arcascope/circadian) package. It burns in two weeks of
   your average schedule, then replays your logged nights hour by hour, with sleep forced to match your log.
3. **Ask "what if".** From the end of your log, it copies the model and tries bedtimes from 9 pm to 1 am,
   reporting when sleep comes and how much you get before your alarm.
4. **Explain.** A coach turns the numbers into a few plain sentences.

The model was calibrated so a regular 11 pm to 7 am sleeper falls asleep before midnight; the stock settings put
sleep about two hours late, which would have told students to stay up later.

**Stack:** Python, FastAPI, NumPy, the `circadian` package; plain HTML, CSS and JavaScript with an SVG dial.
Hosted free on Vercel. Tests: `python -m pytest tests`.

## Limits, honestly, and what Twin does about them

- **Light is estimated, not measured.** Twin assumes bright days and dim evenings. *Fix:* the morning check-in asks
  whether you got outside within an hour of waking, and that light goes into the model for that day.
- **A textbook model is not your body.** *Fix:* when you say when you actually fell asleep, Twin learns how long
  you usually take and starts from that, adding only the model's extra delay for going to bed earlier than usual.
  It also shows how far its guesses were off.
- **A plan can ask for the impossible.** Bedtime = alarm minus the sleep you need is often earlier than your body
  can fall asleep. *Fix:* the seven night reset tries each night before committing to it, and only moves bedtime
  earlier when the model says you'd fall asleep within 20 minutes. If that never reaches your goal in a week, it
  says so and stops short instead of pretending.
- **Typed logs have no dates.** Twin dates them ending last night and says which dates it used; any night can be
  removed from the calendar.
- **Nights live in one browser.** Nothing leaves your device. *Fix:* save a backup file and restore it elsewhere.
- **One week is not much.** Confidence is shown as low under ten nights.
- **Privacy.** Your log is sent to Twin's server to run the model and is not stored there. History and check-ins
  stay in your browser. A friend link carries the week in the part of the URL after `#`, which browsers do not send
  to servers; anyone you give the link to can read that week.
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

| Prediction | Mean error | Median error |
|---|---|---|
| Raw model (first version) | 30 min | 8 min |
| Bedtime + 15 minutes | 10 min | 11 min |
| Bedtime + your own average so far | 6 min | 4 min |
| Twin now: your usual time to fall asleep + the model's extra delay for an earlier bedtime | 11 min | 5 min |

Split by bedtime (`validate/fitbit.py` prints this too):

| Mean error, minutes | Usual bedtime (371 nights) | Earlier than usual (105 nights) |
|---|---|---|
| Bedtime + 15 minutes | 10 | 11 |
| Your own average | 5 | 8 |
| Twin | 5 | 33 |

What it showed, plainly:

- **At your usual bedtime, Twin ties your own average**, because it now starts from your own usual time to fall
  asleep (15 minutes, the lab figure for healthy teens, until you've checked in 3 times). The raw model alone was
  30 minutes off.
- **Before an earlier bedtime, the model warns you'll lie awake ~30 minutes longer. The wearables saw ~3** (7 to 10
  minutes). The direction matches; the size does not. Fitted to this data person by person, the best weight for the
  model's extra delay is zero. Two reasons it might still be right: a Fitbit starts its sleep record when you go
  still, not when you get into bed, so it is blind to exactly this lying-awake time; and these are adults who chose
  their own bedtimes, not teens told to go to bed early. Two reasons it might be wrong: the model is a population
  model, and its "forbidden zone" before sleep may be narrower in real people. Settling it needs lights-out times,
  which is what Twin's check-in collects. Until then, Twin shows these warnings as model estimates.
- **So why not just use your average?** Because your average can only repeat last week. It cannot say what an
  earlier bedtime, a week of morning light or an exam on Thursday will do to your clock. That is Twin's job, and it
  is the part that still needs real-world proof.

**Alertness.** The model falls asleep when sleep pressure crosses a threshold set by the body clock. Twin's
alertness score is how far below that threshold you are, scaled so a well-rested regular sleeper at their best is
100 and the edge of sleep is 0. It is the model's own quantity, not a separate guess, and it has not been checked
against measured alertness or test scores.

## AI tools and APIs used

- **Claude Code** (Anthropic) helped design and write this project.
- **Claude API coach:** `coach.py` has a Claude-powered coach and a parser for very messy logs, with structured
  output and an automatic fallback. It is **switched off in the free demo** (no paid API key); the demo uses the
  rule-based coach and parser. Set `TWIN_AI=1` and `ANTHROPIC_API_KEY` to switch it on.
- **APIs and data:** the `circadian` package (Arcascope) and the Skeldon 2023 model. No user data is stored.

## Run it locally

```bash
pip install -r requirements.txt
uvicorn api:app --reload
```

Then open http://localhost:8000.
