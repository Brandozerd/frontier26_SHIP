"""Twin: turns a plain-text sleep log into body-clock results, using engine.py."""
import copy
import re

import engine

DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
FREE_NIGHTS = {"fri", "sat"}  # no school the next morning
TIME = r"(\d{1,2})(?::(\d{2}))?\s*(am|pm)?"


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


def checks(nights, alarm, last=7):
    """For nights where the user said when they fell asleep, what did the model predict from the nights before?"""
    out = []
    for i, n in enumerate(nights):
        if n.get("asleep") is None or i < 3:
            continue
        m, state, t_end, _ = engine.simulate([(x["bed"], x["wake"]) for x in nights[:i]], outside=_outside(nights[:i]))
        r = _tonight(m, state, t_end, n["bed"], alarm)
        if not r:
            continue
        gap = ((n["asleep"] - r["asleep"] + 12) % 24 - 12) * 60
        out.append({"date": n.get("date"), "day": n.get("day"), "bed": n["bed"], "predicted": r["asleep"],
                    "actual": n["asleep"], "gap_min": round(gap)})
    return out[-last:]


def _personalize(row, offset_min, alarm):
    if not offset_min:
        return row
    asleep = (max(engine.evening(row["asleep"]) + offset_min / 60, engine.evening(row["bed"]))) % 24
    slept = max(0.0, min(row["slept_h"] + (engine.evening(row["asleep"]) - engine.evening(asleep)), (alarm - asleep) % 24))
    return dict(row, asleep=round(asleep, 2), latency_min=round((engine.evening(asleep) - engine.evening(row["bed"])) * 60),
                slept_h=round(slept, 2))


def analyze(nights, alarm=6.0, need=8.5):
    nights = nights[-21:]
    pairs = [(n["bed"], n["wake"]) for n in nights]
    m, state, t_end, trace = engine.simulate(pairs, outside=_outside(nights))
    dlmos = engine.dlmo_hours(m, trace)
    dlmo = dlmos[-1] if dlmos else None
    dlmo = None if dlmo is None else round(float(dlmo), 2)
    temp_low = None if dlmo is None else round((dlmo + m.cbt_to_dlmo) % 24, 2)

    durations = [_duration(n) for n in nights]
    last7 = durations[-7:]
    debt = sum(max(0.0, need - d) for d in last7)

    free = [_midsleep(n) for n in nights if n["day"] in FREE_NIGHTS]
    school = [_midsleep(n) for n in nights if n["day"] and n["day"] not in FREE_NIGHTS]
    jetlag = (sum(free) / len(free) - sum(school) / len(school)) if free and school else None

    checked = checks(nights, alarm)
    offset = round(sum(c["gap_min"] for c in checked) / len(checked)) if len(checked) >= 3 else None
    rows = [_personalize(r, offset, alarm) for r in
            (_tonight(m, state, t_end, (21 + q / 4) % 24, alarm) for q in range(17)) if r]
    best = max(rows, key=lambda r: (r["slept_h"], -r["latency_min"])) if rows else None
    last_day = next((n["day"] for n in reversed(nights) if n["day"]), None)

    return {
        "nights": [dict(n, slept_h=round(_duration(n), 2)) for n in nights],
        "melatonin_onset": dlmo, "temp_low": temp_low,
        "debt_h": round(debt, 1), "need_h": need, "avg_h": round(sum(last7) / len(last7), 2),
        "social_jetlag_h": None if jetlag is None else round(jetlag, 1),
        "alarm": alarm, "tonight": rows, "best": best,
        "plan": plan(m, state, t_end, pairs, [n["day"] for n in nights], alarm, need, best),
        "body_offset_h": None if dlmo is None else round(float(dlmo - reference_dlmo()), 1),
        "checks": checked, "personal_offset_min": offset,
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


MAX_LATENCY = 20  # minutes; a bedtime the model says you'd lie awake longer than this is not one to ask for


def plan(m, state, t_end, pairs, logged_days, alarm, need, best):
    """A 7 night reset: wake at the alarm (an hour later before free days), morning light, dim evenings,
    and a bedtime walked from tonight's best toward `alarm - need`, but only as early as the model says
    you'd fall asleep within MAX_LATENCY minutes. Each night is probed before it is committed."""
    target = (alarm - need) % 24
    start = engine.evening(best["bed"] if best else pairs[-1][0])
    goal = engine.evening(target)
    last_day = next((d for d in reversed(logged_days) if d), None)
    days = [DAYS[(DAYS.index(last_day) + k + 1) % 7] if last_day else None for k in range(7)]

    m2, s, t = copy.deepcopy(m), state.copy(), t_end
    trace, nights, prev = [], [], start
    for k, day in enumerate(days):
        wake_t, eve = t, (t // 24) * 24 + 18
        dim = lambda x: MORNING_LUX if x - wake_t < 1 else engine.awake_lux(x % 24)
        s, t = engine.run_span(m2, s, t, eve, dim, False, trace)
        want = max(goal, start - (start - goal) * (k + 1) / 7)
        cands = [want + q / 4 for q in range(int((prev + 1.5 - want) * 4) + 1)]  # may hold or step back
        tried = [r for r in (_tonight(m2, s, t, round(c * 4) / 4 % 24, alarm) for c in cands) if r]
        ok = [r for r in tried if r["latency_min"] <= MAX_LATENCY]
        pick = ok[0] if ok else (min(tried, key=lambda r: r["latency_min"]) if tried else None)
        bed = pick["bed"] if pick else prev % 24
        asleep = pick["asleep"] if pick else bed
        wake = alarm + 1 if day in FREE_NIGHTS else alarm
        bed_t, asleep_t, wake_t = eve - 18 + engine.evening(bed), eve - 18 + engine.evening(asleep), eve + 6 + wake
        evening_light = lambda x: 0.0 if x >= bed_t else DIM_LUX if x >= bed_t - 2 else engine.awake_lux(x % 24)
        s, t = engine.run_span(m2, s, t, asleep_t, evening_light, False, trace)
        s, t = engine.run_span(m2, s, t, wake_t, None, True, trace)
        nights.append({"day": day, "bed": bed, "wake": wake, "dim": (bed - 2) % 24, "light_until": (wake + 1) % 24,
                       "asleep": round(asleep, 2), "latency_min": pick["latency_min"] if pick else None,
                       "slept_h": round((wake - asleep) % 24, 2)})
        prev = engine.evening(bed)
    dl = engine.dlmo_hours(m2, trace)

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
