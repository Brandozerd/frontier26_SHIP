import engine
import twin


def _state():
    p = [(23.5, 7.0)] * 7
    m, s, t, _ = engine.simulate(p)
    return m, s, t, p


def test_small_shift_is_no_trip():
    assert twin.trip(*_state(), 0.5) is None


def test_prep_never_slower_and_direction():
    for shift in (-6, 3, 6):
        r = twin.trip(*_state(), shift)
        assert r["direction"] == ("east" if shift > 0 else "west")
        assert r["days_prepped"] <= r["days_straight"]
