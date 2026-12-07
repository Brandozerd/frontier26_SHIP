"""Twin: turns a plain-text sleep log into body-clock results, using engine.py."""
import copy
import math
import re

import engine

DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
FREE_NIGHTS = {"fri", "sat"}  # no school the next morning
TIME = r"(\d{1,2})(?:[:.](\d{2}))?\s*(am|pm)?"


class ParseError(ValueError):
    def __init__(self, line, why):
        super().__init__(f"{why}: \"{line}\"")
        self.line, self.why = line, why


def _hour(h, m, ampm, is_bed):
    h = int(h) + (int(m) / 60 if m else 0)
    ampm = ampm or None
    if ampm == "pm" and h < 12:
        h += 12
    elif ampm == "am" and h >= 12:
        h -= 12
    elif ampm is None and is_bed:
        if 12 <= h < 13:
            h -= 12          # "12:30" at bedtime means just after midnight
        elif 6 <= h < 12:
            h += 12          # "11" at bedtime means 11pm
    return h % 24


DAY_RE = r"\b(mon|tue|wed|thu|fri|sat|sun)[a-z]*"


def _clean(s):
    s = re.sub(r"\b([ap])\.\s?m\.?", r"\1m", s)                       # "p.m." -> "pm"
    s = re.sub(r"\b\d+(?:\.\d+)?\s*(?:hours?|hrs?|h|mins?|minutes?)\b", " ", s)  # durations are not times
    s = re.sub(r"\bhalf past (\d{1,2})\b", r"\1:30", s)
    s = re.sub(r"\bhalf (\d{1,2})\b", r"\1:30", s)                     # "half 12" -> 12:30, as said in the UK
    s = re.sub(r"\bquarter past (\d{1,2})\b", r"\1:15", s)
    s = re.sub(r"\bquarter to (\d{1,2})\b", lambda m: f"{(int(m.group(1)) - 1) % 12 or 12}:45", s)
    s = re.sub(r"\bmidnight\b", "12am", s)
    return re.sub(r"\bnoon\b", "12pm", s)


def _days(s):
    return re.findall(DAY_RE, s)


def _times(s):
    return re.findall(TIME, re.sub(DAY_RE, "", _clean(s)))


def _chunks(text):
    """One chunk per night. Commas split nights only when a new day starts after a full night,
    so 'went to bed at 11 wed, up at 6' stays one night."""
    for line in re.split(r"[\n;]+", text.lower()):
        cur = []
        for piece in (p.strip() for p in line.split(",")):
            if not piece:
                continue
            if cur and _days(piece) and len(_times(" ".join(cur))) >= 2:
                yield " ".join(cur)
                cur = []
            cur.append(piece)
        if cur:
            yield " ".join(cur)


def parse_log(text):
    """Lines like 'mon bed 1:30 woke 6 alarm', 'went to bed at 11 wed, up at 6',
    or 'thursday same as monday'. Returns a list of night dicts."""
    nights = []
    for line in _chunks(text):
        days, times = _days(line), _times(line)
        day = days[0] if days else None
        if day is None and nights and nights[-1]["day"]:
            day = DAYS[(DAYS.index(nights[-1]["day"]) + 1) % 7]  # no day given: the next one
        alarm = bool(re.search(r"\b(alarm|school)\b", line))
        if len(times) < 2 and re.search(r"\bsame\b", line) and nights:
            ref = next((n for n in reversed(nights) if len(days) > 1 and n["day"] == days[1]), nights[-1])
            nights.append(dict(ref, day=day, alarm=ref["alarm"] or alarm))
            continue
        if not times and not days and nights:  # a note like 'alarm' on its own belongs to the night before
            nights[-1]["alarm"] |= alarm
            continue
        if len(times) < 2:
            raise ParseError(line, "Need a bedtime and a wake time")
        bed = _hour(*times[0], is_bed=True)
        wake = _hour(*times[1], is_bed=False)
        nights.append({"day": day, "bed": bed, "wake": wake, "alarm": alarm})
    if len(nights) < 3:
        raise ParseError(text.strip()[:60], "Log at least three nights")
    return nights


def _duration(n):
    return (n["wake"] - n["bed"]) % 24


def _midsleep(n):
    bed = n["bed"] if n["bed"] >= 12 else n["bed"] + 24
    return (bed + _duration(n) / 2)  # hours after the evening's midnight-24


REF_SCHEDULE = [(23.0, 7.0)] * 14  # a regular 11 pm to 7 am sleeper, the "local time" reference
_ref_dlmo = None


def reference_dlmo():
    global _ref_dlmo
    if _ref_dlmo is None:
        m, _, _, trace = engine.simulate(REF_SCHEDULE)
        _ref_dlmo = engine.dlmo_hours(m, trace)[-1]
    return _ref_dlmo


def _outside(nights):
    return [bool(n.get("outside")) for n in nights] if any(n.get("outside") for n in nights) else None


DEFAULT_LATENCY = 15  # minutes to fall asleep at your usual bedtime until you've told Twin 3 times (lab teens: 12-16)


def _usual_bed(nights):
    return (sum(engine.evening(n["bed"]) for n in nights[-7:]) / len(nights[-7:])) % 24


def _usual_latency(nights):
    """Your own typical minutes to fall asleep, from check-ins; the population figure until there are 3."""
    told = sorted(((n["asleep"] - n["bed"]) % 24) * 60 for n in nights if n.get("asleep") is not None)
    told = [x for x in told if x < 180]
    return round(told[len(told) // 2]) if len(told) >= 3 else DEFAULT_LATENCY, len(told)


READY_GAP = 2.0  # hours from melatonin onset to sleep in teens and young adults (Sletten 2010; Crowley 2014)


def _predict(nights, alarm):
    """When sleep comes if you go to bed at `bed`: your own usual time to fall asleep, nothing more.
    On open Fitbit data (validate/fitbit.py) this beat every model-based guess; the model's extra wait
    for earlier bedtimes made predictions worse, so Twin no longer adds it."""
    base, _ = _usual_latency(nights)

    def at(bed):
        asleep = (bed + base / 60) % 24
        return {"bed": bed, "asleep": round(asleep, 2), "latency_min": base, "slept_h": round((alarm - asleep) % 24, 2)}
    return at


def _quarter_up(h):
    return math.ceil(round(h * 4, 6)) / 4


def _best(window, alarm, need, base):
    """Bed early enough for the sleep you need, but not before your body's sleep window opens."""
    want = engine.evening((alarm - need) % 24) - base / 60
    bed = _quarter_up(max(want, engine.evening(window) - base / 60)) if window is not None else _quarter_up(want)
    return min(max(bed, 21.0), 25.0) % 24


def _window(m, state, t):
    """Your body's sleep window tonight: about READY_GAP hours after melatonin onset, which the model moves
    with the light you got. Probed on a copy from `t` (an evening) through a dim night."""
    trace = []
    engine.run_span(copy.deepcopy(m), state.copy(), t, t + 16, lambda x: DIM_LUX, False, trace)
    d = engine.dlmo_hours(None, trace)
    return None if not d else (d[0] + READY_GAP) % 24


def checks(nights, alarm, last=7):
    """For nights where the user said when they fell asleep, what did Twin predict from the nights before?"""
    out = []
    for i, n in enumerate(nights):
        if n.get("asleep") is None or i < 3:
            continue
        m, state, t_end, _ = engine.simulate([(x["bed"], x["wake"]) for x in nights[:i]], outside=_outside(nights[:i]))
        r = _predict(nights[:i], alarm)(n["bed"])
        if not r:
            continue
        gap = ((n["asleep"] - r["asleep"] + 12) % 24 - 12) * 60
        out.append({"date": n.get("date"), "day": n.get("day"), "bed": n["bed"], "predicted": r["asleep"],
                    "actual": n["asleep"], "gap_min": round(gap)})
    return out[-last:]


def analyze(nights, alarm=6.0, need=8.5, exam_day=None, exam_at=None, trip_shift=None):
    nights = nights[-21:]
    pairs = [(n["bed"], n["wake"]) for n in nights]
    m, state, t_end, trace = engine.simulate(pairs, outside=_outside(nights))
    dlmos = engine.dlmo_hours(m, trace)
    dlmo = dlmos[-1] if dlmos else None
    dlmo = None if dlmo is None else round(float(dlmo), 2)
    temp_low = None if dlmo is None else round((dlmo + engine.CBT_TO_DLMO) % 24, 2)

    durations = [_duration(n) for n in nights]
    last7 = durations[-7:]
    debt = sum(max(0.0, need - d) for d in last7)

    free = [_midsleep(n) for n in nights if n["day"] in FREE_NIGHTS]
    school = [_midsleep(n) for n in nights if n["day"] and n["day"] not in FREE_NIGHTS]
    jetlag = (sum(free) / len(free) - sum(school) / len(school)) if free and school else None

    checked = checks(nights, alarm)
    usual_latency, told = _usual_latency(nights)
    window = None if dlmo is None else round((dlmo + READY_GAP) % 24, 2)
    at = _predict(nights, alarm)
    rows = [dict(r, before_window=window is not None and engine.evening(r["asleep"]) < engine.evening(window) - 0.01)
            for r in (at((21 + q / 4) % 24) for q in range(17))]
    best_bed = _best(window, alarm, need, usual_latency)
    best = next(r for r in rows if abs(r["bed"] - best_bed) < 0.01)
    last_day = next((n["day"] for n in reversed(nights) if n["day"]), None)

    return {
        "nights": [dict(n, slept_h=round(_duration(n), 2)) for n in nights],
        "melatonin_onset": dlmo, "temp_low": temp_low, "window_opens": window,
        "debt_h": round(debt, 1), "need_h": need, "avg_h": round(sum(last7) / len(last7), 2),
        "social_jetlag_h": None if jetlag is None else round(jetlag, 1),
        "alarm": alarm, "tonight": rows, "best": best,
        "plan": plan(m, state, t_end, pairs, [n["day"] for n in nights], alarm, need, best, usual_latency),
        "body_offset_h": None if dlmo is None else round(float(dlmo - reference_dlmo()), 1),
        "checks": checked, "usual_latency_min": usual_latency, "latency_learned": told >= 3,
        "tomorrow": tomorrow(m, state, t_end, best, alarm),
        "exam": exam(m, state, t_end, pairs, [n["day"] for n in nights], alarm, need, best, exam_day, exam_at, usual_latency)
        if exam_day and exam_at is not None else None,
        "trip": trip(m, state, t_end, pairs, trip_shift) if trip_shift is not None else None,
        "confidence": "low" if len(nights) < 10 else "medium",
    }


def _tonight(m, state, t_end, bed, alarm):
    """What if you go to bed at `bed` after the state at `t_end`? None if sleep never comes."""
    r = engine.what_if(copy.deepcopy(m), state.copy(), t_end, bed)
    if r["latency_min"] is None:
        return None
    asleep = (bed + r["latency_min"] / 60) % 24
    slept = min(r["slept_h"], (alarm - asleep) % 24)
    return {"bed": bed, "asleep": round(asleep, 2), "latency_min": r["latency_min"],
            "natural_wake": None if r["wake"] is None else float(r["wake"]), "slept_h": round(float(slept), 2),
            "alarm_cuts": r["wake"] is not None and (r["wake"] - alarm) % 24 < 12}


MORNING_LUX, DIM_LUX = 5000.0, 20.0  # outdoor light in the first hour awake; dim screens and lamps before bed


MAX_STEP = 0.25  # hours earlier per night at most: the usual advice is to move bedtime in 15 minute steps


def _walk(m, state, t_end, start, goal, days, wakes, base):
    """Night by night: morning light after each wake, dim evenings, bedtime stepped from `start` toward `goal`,
    but never before that night's sleep window (see _window), which the light so far has moved.
    Returns the nights, the trace, and the model, state and time at the last wake."""
    m2, s, t = copy.deepcopy(m), state.copy(), t_end
    trace, nights, n, prev = [], [], len(days), start
    for k, (day, wake) in enumerate(zip(days, wakes)):
        wake_t, eve = t, (t // 24) * 24 + 18
        dim = lambda x: MORNING_LUX if x - wake_t < 1 else engine.awake_lux(x % 24)
        s, t = engine.run_span(m2, s, t, eve, dim, False, trace)
        want = max(goal, start - (start - goal) * k / max(n - 1, 1))  # night 1 is tonight: the headline bedtime
        win = _window(m2, s, t)
        floor = engine.evening(win) - base / 60 if win is not None else want
        bed = min(_quarter_up(max(want, floor, prev - MAX_STEP)), start)
        prev = bed
        asleep = bed + base / 60
        bed_t, asleep_t, wake_t = eve - 18 + bed, eve - 18 + asleep, eve + 6 + wake
        evening_light = lambda x: 0.0 if x >= bed_t else DIM_LUX if x >= bed_t - 2 else engine.awake_lux(x % 24)
        s, t = engine.run_span(m2, s, t, asleep_t, evening_light, False, trace)
        s, t = engine.run_span(m2, s, t, wake_t, None, True, trace)
        nights.append({"day": day, "bed": bed % 24, "wake": wake, "dim": (bed - 2) % 24, "light_until": (wake + 1) % 24,
                       "asleep": round(asleep % 24, 2), "latency_min": base, "window": None if win is None else round(win, 2),
                       "slept_h": round((wake - asleep) % 24, 2)})
    return nights, trace, m2, s, t


def _next_days(logged_days, n):
    last_day = next((d for d in reversed(logged_days) if d), None)
    return [DAYS[(DAYS.index(last_day) + k + 1) % 7] if last_day else None for k in range(n)]


def plan(m, state, t_end, pairs, logged_days, alarm, need, best, base=DEFAULT_LATENCY):
    """A 7 night reset: wake at the alarm (an hour later before free days), morning light, dim evenings,
    and a bedtime walked from tonight's best toward `alarm - need` (see _walk)."""
    target = (alarm - need - base / 60) % 24
    start = engine.evening(best["bed"] if best else pairs[-1][0])
    goal = engine.evening(target)
    days = _next_days(logged_days, 7)
    nights, trace, *_ = _walk(m, state, t_end, start, goal, days, [alarm + 1 if d in FREE_NIGHTS else alarm for d in days], base)
    dl = engine.dlmo_hours(m, trace)

    m3 = copy.deepcopy(m)
    _, _, utrace = engine.run_days(m3, state.copy(), t_end, (pairs[-7:] * 7)[:7], lambda x: engine.awake_lux(x % 24))
    udl = engine.dlmo_hours(m3, utrace)
    school = lambda ns: [n for n in ns if n["day"] not in FREE_NIGHTS] or ns
    logged = school([{"day": d, "slept_h": (w - b) % 24} for (b, w), d in zip(pairs[-7:], logged_days[-7:])])
    return {
        "nights": nights, "target_bed": target, "final_bed": nights[-1]["bed"],
        "reaches_target": abs(engine.evening(nights[-1]["bed"]) - goal) < 0.01,
        "usual": {"melatonin_onset": round(float(udl[-1]), 2) if udl else None,
                  "slept_h": round(sum(n["slept_h"] for n in logged) / len(logged), 1)},
        "plan": {"melatonin_onset": round(float(dl[-1]), 2) if dl else None,
                 "slept_h": round(sum(n["slept_h"] for n in school(nights)) / len(school(nights)), 1)},
    }


# Alertness: how far sleep pressure sits below the model's fall-asleep threshold, scored so that a
# well-rested regular sleeper (11 pm to 7 am) at their best is 100 and the edge of sleep is 0.
_ref_peak = None


def reference_peak():
    global _ref_peak
    if _ref_peak is None:
        m, state, t_end, _ = engine.simulate(REF_SCHEDULE)
        curve, _ = engine.day_after(m, state, t_end, 23.0, 7.0)
        _ref_peak = max(v for _, v in curve)
    return _ref_peak


def score(margin):
    return max(0, min(100, round(margin / reference_peak() * 100)))


def tomorrow(m, state, t_end, best, alarm):
    """Alertness through tomorrow, if you go to bed at tonight's best time and get up with the alarm."""
    if not best:
        return None
    curve, _ = engine.day_after(copy.deepcopy(m), state.copy(), t_end, best["asleep"], alarm)
    pts = [{"h": h, "score": score(v)} for h, v in curve]
    win = max(range(len(pts) - 4), key=lambda i: sum(p["score"] for p in pts[i:i + 5]))
    after = lambda h: engine.evening(h) if h < alarm else h  # hours after waking sort in order
    mid = [p for p in pts if 12 <= p["h"] <= 18]
    dip = min(mid, key=lambda p: p["score"]) if mid else None
    groggy = next((p["h"] for p in pts if p["score"] >= 50), None)
    return {"curve": pts, "peak": {"from": pts[win]["h"], "to": pts[win + 4]["h"], "score": max(p["score"] for p in pts[win:win + 5])},
            "dip": dip, "waking_score": pts[0]["score"], "clear_by": groggy}


def exam(m, state, t_end, pairs, logged_days, alarm, need, best, day, at, base=DEFAULT_LATENCY):
    """Plan the nights before an exam on `day` at `at` (clock hour) so you're as sharp as possible then.
    Wake 90 minutes before it that morning; compare with carrying on as logged."""
    upcoming = _next_days(logged_days, 7)
    if day not in DAYS or upcoming[0] is None:
        return None
    n = (DAYS.index(day) - 1 - DAYS.index(upcoming[0])) % 7 + 1  # tonight through the night before the exam
    days = upcoming[:n]
    exam_wake = max(at - 1.5, 4.0)
    wakes = [alarm] * (n - 1) + [min(exam_wake, alarm) if n > 1 else exam_wake]
    goal = engine.evening((wakes[-1] - need - base / 60) % 24)
    start = engine.evening(best["bed"] if best else pairs[-1][0])

    def at_exam(m2, s, t):
        target = (t // 24) * 24 + at
        s, t = engine.run_span(m2, s, t, target, lambda x: engine.awake_lux(x % 24), False)
        return score(engine.margin(m2, s))

    nights, _, m2, s, t = _walk(m, state, t_end, start, goal, days, wakes, base)
    planned = at_exam(m2, s, t)
    usual = [(b, w) for b, w in (pairs[-7:] * 7)[:n]]
    usual[-1] = (usual[-1][0], wakes[-1])
    m3 = copy.deepcopy(m)
    s3, t3, _ = engine.run_days(m3, state.copy(), t_end, usual, lambda x: engine.awake_lux(x % 24))
    carry = at_exam(m3, s3, t3 - engine.DT)
    return {"day": day, "at": at, "wake": wakes[-1], "nights": nights, "plan_score": planned, "usual_score": carry,
            "usual_bed": usual[-1][0]}


SAMPLE = """mon bed 12:30 woke 6:30 alarm
tue bed 1 woke 6:30 alarm
wed bed 11:30 woke 6:30 alarm
thu bed 12:30 woke 6:30 alarm
fri bed 2 woke 10:30
sat bed 2:30 woke 11
sun bed 11 woke 6:30 alarm"""

if __name__ == "__main__":
    import json
    print(json.dumps(analyze(parse_log(SAMPLE)), indent=1)[:2500])


TRIP_STEP = 1.0  # hours per prep day: the usual travel advice shifts sleep about an hour a day before you go
TRIP_TAU = 24.2  # hours: the average human body clock runs a little long (Czeisler 1999: 24.18 h), which is why
# flying west is easier. The rest of Twin keeps 24.0, the period it was checked with.


def _off(a, b):
    return ((a - b + 12) % 24) - 12


def _bright(w):
    return lambda x: engine.MORNING_OUT_LUX if 0 <= (x % 24 - w) % 24 < 1 else engine.awake_lux(x % 24)


def _dusk(b):
    return lambda x: engine.MORNING_OUT_LUX if 0 < (b - x % 24) % 24 <= 2 else engine.awake_lux(x % 24)


def trip(m, state, t_end, pairs, shift, prep_days=3, max_days=14):
    """Jet lag: you fly `shift` hours east (+) or west (-) and sleep at your usual clock times there.
    Model estimate of days until melatonin onset sits within an hour of local time:
    - straight: fly, live on local time with ordinary light;
    - plan: up to `prep_days` of shifting sleep an hour a day before you go (morning light east, evening light
      west), then on arrival bright light in the 3 hours on the helpful side of your body-temperature low and dim
      light in the 3 hours on the other side (the standard jet lag light plan, e.g. Eastman & Burgess 2009).
    Untested on real travellers."""
    shift = max(-12.0, min(12.0, float(shift)))
    if abs(shift) < 1:
        return None
    m = copy.deepcopy(m)
    m.tauc = TRIP_TAU
    week = pairs[-7:]
    bed = (sum(engine.evening(b) for b, _ in week) / len(week)) % 24
    wake = sum(w for _, w in week) / len(week)
    tr0 = engine.run_days(copy.deepcopy(m), state.copy(), t_end, [(bed, wake)] * 4, lambda t: engine.awake_lux(t % 24))[2]
    home = engine.dlmo_hours(None, tr0)
    if not home:
        return None
    target = (home[-1] - shift) % 24  # the same local clock time, written in home hours
    east = shift > 0
    steps = min(prep_days, int(abs(shift) / TRIP_STEP))
    first = {}

    def go(plan):
        m2, s, t, dl = copy.deepcopy(m), state.copy(), t_end, home[-1]
        for k in range(1, (steps if plan else 0) + 1):
            d = -k * TRIP_STEP if east else k * TRIP_STEP
            b, w = (bed + d) % 24, (wake + d) % 24
            s, t, tr = engine.run_days(m2, s, t, [(b, w)], _bright(w) if east else _dusk(b))
            q = engine.dlmo_hours(None, tr)
            dl = q[-1] if q else dl
        lb, lw = (bed - shift) % 24, (wake - shift) % 24
        for day in range(1, max_days + 1):
            low = (dl + engine.CBT_TO_DLMO) % 24  # body-temperature low, home hours

            def light(x, low=low):
                base = engine.awake_lux((x + shift) % 24)
                if not plan:
                    return base
                after = _off(x % 24, low)  # hours after the low
                good, bad = (0 <= after < 3, -3 <= after < 0) if east else (-3 <= after < 0, 0 <= after < 3)
                return engine.MORNING_OUT_LUX if good else min(base, DIM_LUX) if bad else base
            if plan and day == 1:
                start = (low + (0 if east else -3) + shift) % 24
                first.update(seek=round(float(start), 2), avoid=round(float((start + (-3 if east else 3)) % 24), 2))
            s, t, tr = engine.run_days(m2, s, t, [(lb, lw)], light)
            q = engine.dlmo_hours(None, tr)
            dl = q[-1] if q else dl
            if q and abs(_off(dl, target)) <= 1.0:
                return day
        return None

    straight, planned = go(False), go(True)
    return {"shift_h": shift, "direction": "east" if east else "west", "prep_days": steps,
            "days_straight": straight, "days_prepped": planned, "max_days": max_days,
            "light_seek_from": first.get("seek"), "light_avoid_from": first.get("avoid"),
            "rule_of_thumb_days": round(abs(shift) / (1.0 if east else 1.5))}
