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
    assert p["nights"][-1]["bed"] == p["target_bed"] == 22.0
    assert p["plan"]["melatonin_onset"] < p["usual"]["melatonin_onset"]
    assert p["plan"]["asleep"] <= p["usual"]["asleep"]
