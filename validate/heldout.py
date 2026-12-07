"""Held-out check of what Twin actually tells you, on the open Fitabase Fitbit data (Zenodo 53894, CC BY 4.0).

    python validate/heldout.py <folder with the unzipped data>

Twin's rules were chosen on all 22 people in validate/fitbit.py, so that result is in-sample. Here:

1. Fall-asleep time, held out by person. People are split into two fixed halves (by sorted Id). Each half is
   scored on its own, and a bootstrap over people gives the uncertainty of Twin vs the plain personal average.
2. Tonight's bedtime. Twin says not to go to bed before your body's sleep window opens (melatonin onset + 2 h,
   from the model run on your earlier nights only). If that rule means something, nights in bed before the window
   should take longer to fall asleep. Compared with the obvious baseline: "earlier than your usual by 30+ min".
3. Alertness and exam plans: this data has no alertness or test scores, so they are NOT checked here.
"""
import random
import statistics
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine  # noqa: E402
import twin  # noqa: E402
from fitbit import gap, nights_from, runs  # noqa: E402

LONG = 20  # minutes: a night that took long to fall asleep


def rows_for(nights):
    out = []
    for uid, user in nights.groupby("id"):
        for run in runs(user):
            for i in range(3, len(run)):
                before, n = run[:i][-21:], run[i]
                told = [{"bed": x.bed, "wake": x.wake, "asleep": x.asleep} for x in before]
                m, state, t_end, _ = engine.simulate([(x.bed, x.wake) for x in before])
                window = twin._window(m, state, t_end)
                usual = statistics.mean(engine.evening(x.bed) for x in before)
                past_lat = statistics.mean(x.latency for x in before)
                out.append({"id": uid,
                            "twin": gap(twin._predict(told, 6.5)(n.bed)["asleep"], n.asleep),
                            "own_mean": gap(n.bed + past_lat / 60, n.asleep),
                            "latency": n.latency,
                            "before_window": None if window is None else engine.evening(n.bed) < engine.evening(window),
                            "early30": usual - engine.evening(n.bed) >= 0.5})
    return pd.DataFrame(out)


def boot(res, reps=2000, seed=1):
    """95% interval of (Twin - own average) mean error, resampling people."""
    ids, rnd, d = sorted(res.id.unique()), random.Random(seed), []
    by = {i: res[res.id == i] for i in ids}
    for _ in range(reps):
        s = pd.concat(by[rnd.choice(ids)] for _ in ids)
        d.append(s.twin.mean() - s.own_mean.mean())
    d.sort()
    return d[int(reps * .025)], d[int(reps * .975)]


def flag_report(res, col, label):
    g = res.dropna(subset=[col])
    yes, no = g[g[col] == True], g[g[col] == False]  # noqa: E712
    if not len(yes) or not len(no):
        print(f"  {label:38s} not enough nights on both sides")
        return
    print(f"  {label:38s} flagged n={len(yes):3d}: mean {yes.latency.mean():4.1f} min, {100 * (yes.latency > LONG).mean():3.0f}% over {LONG}"
          f" | not flagged n={len(no):3d}: mean {no.latency.mean():4.1f} min, {100 * (no.latency > LONG).mean():3.0f}% over {LONG}")


def main(folder):
    res = rows_for(nights_from(folder))
    ids = sorted(res.id.unique())
    halves = {"half A": ids[0::2], "half B": ids[1::2]}
    print(f"{len(res)} nights from {len(ids)} people (adults; the only free per-night data with sleep onset we found)\n")
    print("1. Fall-asleep time, mean error in minutes (each half scored alone)")
    for name, part in halves.items():
        g = res[res.id.isin(part)]
        print(f"  {name}: {len(part)} people, {len(g)} nights   Twin {g.twin.mean():4.1f}   own average {g.own_mean.mean():4.1f}")
    lo, hi = boot(res)
    print(f"  All: Twin {res.twin.mean():.1f} vs own average {res.own_mean.mean():.1f}; "
          f"difference 95% interval over people {lo:+.1f} to {hi:+.1f} min")
    print("\n2. Tonight's bedtime: does 'before your sleep window' predict a slow night?")
    flag_report(res, "before_window", "Twin: bed before the window opens")
    flag_report(res, "early30", "Baseline: 30+ min earlier than usual")
    print("\n3. Alertness and exam plans: not checked (no alertness or test data in this set).")
    return res


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data/fitbit")
