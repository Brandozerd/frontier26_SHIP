import pytest

import twin

MESSY = """monday i crashed around 1:30 and my alarm got me up at 6
tuesday midnight-ish to 6 again, alarm
went to bed at 11 wed, up at 6
thursday same as monday basically
friday stayed up til 1:30, slept in til 10
saturday also 1:30 to 10"""


def test_messy_log():
    got = [(n["day"], n["bed"], n["wake"], n["alarm"]) for n in twin.parse_log(MESSY)]
    assert got == [("mon", 1.5, 6, True), ("tue", 0, 6, True), ("wed", 23, 6, False),
                   ("thu", 1.5, 6, True), ("fri", 1.5, 10, False), ("sat", 1.5, 10, False)]


def test_one_line_with_commas():
    nights = twin.parse_log("mon bed 1:30 woke 6 alarm, tue bed 12 woke 6, wed 11 to 6")
    assert [n["day"] for n in nights] == ["mon", "tue", "wed"]
    assert [n["bed"] for n in nights] == [1.5, 0, 23]


@pytest.mark.parametrize("text,bed", [("bed 12:30 woke 7", 0.5), ("bed 11 woke 7", 23),
                                      ("bed 9pm woke 6", 21), ("bed 1am woke 9", 1)])
def test_bedtime_guess(text, bed):
    assert twin.parse_log("\n".join([text] * 3))[0]["bed"] == bed


def test_missing_wake_time_names_the_line():
    with pytest.raises(twin.ParseError) as e:
        twin.parse_log("mon bed 1 woke 6\ntue bed 1\nwed bed 1 woke 6")
    assert e.value.line == "tue bed 1"


def test_needs_three_nights():
    with pytest.raises(twin.ParseError):
        twin.parse_log("mon bed 1 woke 6\ntue bed 1 woke 6")


def test_regular_sleeper_is_ready_before_midnight():
    nights = twin.parse_log("\n".join(f"{d} bed 11pm woke 7am" for d in twin.DAYS * 2))
    r = twin.analyze(nights, alarm=7.0, need=8.0)
    assert 21 <= r["best"]["asleep"] <= 24          # sleep comes in the evening, not after 1am
    assert r["debt_h"] == 0
    assert r["social_jetlag_h"] == 0


def test_reset_plan_moves_the_clock_earlier():
    r = twin.analyze(twin.parse_log(twin.SAMPLE), alarm=6.5, need=8.5)
    p = r["plan"]
    assert [n["day"] for n in p["nights"]] == ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
    assert p["target_bed"] == 21.75  # 6:30 alarm - 8.5 h - 15 min to fall asleep
    assert p["final_bed"] == p["nights"][-1]["bed"] and p["reaches_target"] == (p["final_bed"] == 21.75)
    assert p["plan"]["melatonin_onset"] < p["usual"]["melatonin_onset"]


def _dated(asleep_late_min=45):
    nights = []
    for k in range(10):
        n = {"bed": 23.5, "wake": 6.5, "alarm": True, "date": f"2026-11-{10 + k}", "day": None}
        if k >= 4:
            n["asleep"] = (23.5 + asleep_late_min / 60) % 24
        nights.append(n)
    return nights


def test_checks_compare_prediction_with_what_you_said():
    out = twin.checks(_dated(), alarm=6.5)
    assert out and all(set(c) >= {"date", "predicted", "actual", "gap_min"} for c in out)


def test_twin_learns_how_long_you_take_to_fall_asleep():
    quick = twin.analyze(_dated(5), alarm=6.5)
    slow = twin.analyze(_dated(60), alarm=6.5)
    assert quick["latency_learned"] and quick["usual_latency_min"] == 5 and slow["usual_latency_min"] == 60
    bed = lambda r: next(t for t in r["tonight"] if t["bed"] == 23.5)
    assert bed(slow)["latency_min"] - bed(quick)["latency_min"] == 55


def test_untold_latency_uses_the_population_default_at_your_usual_bedtime():
    nights = [{"day": None, "bed": 23.5, "wake": 6.5, "alarm": True}] * 7
    row = next(t for t in twin.analyze(nights, alarm=6.5)["tonight"] if t["bed"] == 23.5)
    assert row["latency_min"] == twin.DEFAULT_LATENCY


def test_api_accepts_dated_nights():
    from fastapi.testclient import TestClient
    import api
    r = TestClient(api.app).post("/api/twin", json={"nights": _dated(), "alarm": 6.5, "need": 8.5})
    assert r.status_code == 200
    assert "body_offset_h" in r.json() and r.json()["checks"]


@pytest.mark.parametrize("bed", [23.5, 1.5])
def test_reset_steps_gently_and_never_before_the_sleep_window(bed):
    nights = [{"day": d, "bed": bed, "wake": 6.5, "alarm": True} for d in ["mon", "tue", "wed", "thu", "sun"]]
    p = twin.analyze(nights, alarm=6.5, need=8.5)["plan"]
    beds = [twin.engine.evening(n["bed"]) for n in p["nights"]]
    assert all(a - b <= twin.MAX_STEP + 1e-9 for a, b in zip(beds, beds[1:]))
    assert all(twin.engine.evening(n["asleep"]) >= twin.engine.evening(n["window"]) - 1e-9 for n in p["nights"])
    assert p["plan"]["slept_h"] > p["usual"]["slept_h"]


def test_best_bedtime_is_need_based_but_not_before_the_window():
    regular = twin.analyze([{"day": None, "bed": 23.0, "wake": 7.0, "alarm": False}] * 10, alarm=7.0, need=8.0)
    assert regular["best"]["bed"] == 22.75 and not regular["best"]["before_window"]
    late = twin.analyze(twin.parse_log(twin.SAMPLE), alarm=6.5, need=8.5)
    assert twin.engine.evening(late["best"]["asleep"]) >= twin.engine.evening(late["window_opens"]) - 1e-9
    assert all(t["latency_min"] == late["usual_latency_min"] for t in late["tonight"])


def test_morning_light_moves_the_clock_earlier():
    nights = twin.parse_log(twin.SAMPLE)
    before = twin.analyze(nights, alarm=6.5)["melatonin_onset"]
    lit = [dict(n, outside=True) for n in nights]
    assert twin.analyze(lit, alarm=6.5)["melatonin_onset"] < before


def test_tomorrow_has_a_peak_and_a_regular_sleeper_wakes_sharper():
    regular = twin.analyze([{"day": None, "bed": 23.0, "wake": 7.0, "alarm": False}] * 10, alarm=7.0)["tomorrow"]
    late = twin.analyze(twin.parse_log(twin.SAMPLE), alarm=6.5)["tomorrow"]
    assert 0 <= late["waking_score"] < regular["waking_score"] <= 100
    assert regular["peak"]["score"] >= 90 and 8 <= regular["peak"]["from"] <= 14


def test_exam_plan_beats_carrying_on():
    r = twin.analyze(twin.parse_log(twin.SAMPLE), alarm=6.5, exam_day="thu", exam_at=8.0)["exam"]
    assert [n["day"] for n in r["nights"]] == ["mon", "tue", "wed"]
    assert r["plan_score"] > r["usual_score"]


# Wording students actually type, checked line by line (bed, wake)
PHRASINGS = [
    ("passed out maybe half 12, up at 6:40 for school", 0.5, 6 + 40 / 60),
    ("went to bed around 1 after the game, alarm 6:30", 1, 6.5),
    ("monday: slept 11:30pm - 7am", 23.5, 7),
    ("wednesday fell asleep at like 2 woke up at 10", 2, 10),
    ("thurs bed 11 up 6", 23, 6),
    ("fri 1:30-9:30", 1.5, 9.5),
    ("sat crashed 3am woke noon", 3, 12),
    ("mon 23:30 - 06:30", 23.5, 6.5),
    ("fri asleep 2ish up 11ish", 2, 11),
    ("tuesday slept from midnight to 6", 0, 6),
    ("wed in bed by 11:45, alarm 6:15", 23.75, 6.25),
    ("thu 12.30 - 6.30", 0.5, 6.5),
    ("sat went to bed at half past 12 woke at 9", 0.5, 9),
    ("mon quarter to 12 to 7", 23.75, 7),
    ("tue bed 11:15 p.m. woke 6 a.m.", 23.25, 6),
    ("wed 11 PM - 6 AM", 23, 6),
    ("fri stayed up till 3, slept in till 12", 3, 12),
]


@pytest.mark.parametrize("line,bed,wake", PHRASINGS)
def test_student_wording(line, bed, wake):
    n = twin.parse_log(line + "\nbed 11 woke 7\nbed 11 woke 7")[0]
    assert (n["bed"], n["wake"]) == (bed, wake)


def test_a_duration_is_not_a_bedtime():
    with pytest.raises(twin.ParseError):
        twin.parse_log("mon slept 7 hours, bed 11:30\nbed 11 woke 7\nbed 11 woke 7")


def test_reset_starts_tonight_at_the_headline_bedtime():
    r = twin.analyze(twin.parse_log(twin.SAMPLE), alarm=6.5, need=8.5)
    assert r["plan"]["nights"][0]["bed"] == r["best"]["bed"]
