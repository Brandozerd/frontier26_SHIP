"""Check Twin against real nights: the open Fitabase Fitbit data (Zenodo record 53894, CC BY 4.0).

Download the two zips from https://zenodo.org/records/53894, unzip them, then run
    python validate/fitbit.py <folder with the unzipped data>

For every night that has at least three nights logged before it, Twin predicts when sleep comes
from those earlier nights and that night's bedtime, the same way the app's check-ins do. That is
compared with the Fitbit's own sleep onset, alongside two simple baselines Twin has to beat.
"""
import glob
import statistics
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import engine  # noqa: E402
import twin  # noqa: E402

SETTLE = 10  # minutes of unbroken sleep that count as falling asleep
MIN_HOURS = 3  # shorter records are naps


def nights_from(folder):
    files = glob.glob(f"{folder}/**/minuteSleep_merged.csv", recursive=True)
    df = pd.concat(pd.read_csv(f) for f in files).drop_duplicates(["Id", "date"])
    df["t"] = pd.to_datetime(df["date"], format="%m/%d/%Y %I:%M:%S %p")
    out = []
    for (uid, log), g in df.sort_values("t").groupby(["Id", "logId"]):
        if (g.t.iloc[-1] - g.t.iloc[0]).total_seconds() < MIN_HOURS * 3600:
            continue
        asleep = (g.value == 1).to_numpy()
        onset = next((i for i in range(len(asleep) - SETTLE) if asleep[i:i + SETTLE].all()), None)
        if onset is None:
            continue
        last = len(asleep) - 1 - asleep[::-1].argmax()
        hour = lambda ts: ts.hour + ts.minute / 60
        bed, on, wake = g.t.iloc[0], g.t.iloc[onset], g.t.iloc[last] + pd.Timedelta(minutes=1)
        out.append({"id": uid, "night": (bed - pd.Timedelta(hours=12)).date(), "bed": hour(bed),
                    "asleep": hour(on), "wake": hour(wake), "latency": (on - bed).total_seconds() / 60})
    n = pd.DataFrame(out).sort_values(["id", "night"])
    return n.groupby(["id", "night"]).head(1)  # one main sleep per night


def runs(user):
    """Split a person's nights into runs of consecutive dates."""
    run, prev = [], None
    for r in user.itertuples():
        if prev is not None and (r.night - prev).days != 1:
            yield run
            run = []
        run.append(r)
        prev = r.night
    yield run


def signed(a, b):
    return (((a - b + 12) % 24) - 12) * 60


def gap(a, b):
    return abs(signed(a, b))


def main(folder):
    nights = nights_from(folder)
    rows = []
    for uid, user in nights.groupby("id"):
        for run in runs(user):
            for i in range(3, len(run)):
                before, n = run[:i][-21:], run[i]
                m, state, t_end, _ = engine.simulate([(x.bed, x.wake) for x in before])
                r = twin._tonight(m, state, t_end, n.bed, 6.5)
                if not r:
                    continue
                past_lat = statistics.mean(x.latency for x in before)
                usual = statistics.mean(engine.evening(x.bed) for x in before)
                told = [{"bed": x.bed, "wake": x.wake, "asleep": x.asleep} for x in before]
                app = twin._predict(told, 6.5)(n.bed)
                extra = max(0, r["latency_min"] - (twin._tonight(m, state, t_end, twin._usual_bed(told), 6.5) or r)["latency_min"])
                old = (n.bed + (twin._usual_latency(told)[0] + extra) / 60) % 24
                rows.append({"id": uid, "old": gap(old, n.asleep), "night": n.night, "early": usual - engine.evening(n.bed),
                             "hybrid": gap(app["asleep"], n.asleep) if app else gap(r["asleep"], n.asleep),
                             "twin_signed": signed(r["asleep"], n.asleep), "twin": gap(r["asleep"], n.asleep), "plus15": gap(n.bed + 0.25, n.asleep),
                             "own_mean": gap(n.bed + past_lat / 60, n.asleep), "latency": n.latency,
                             "twin_latency": r["latency_min"],
                             "extra": extra})
    res = pd.DataFrame(rows).sort_values(["id", "night"])
    # What the app does after check-ins: shift Twin by your average miss so far (needs 3 earlier checks)
    res["personal"] = res.groupby("id")["twin_signed"].transform(
        lambda e: (e - e.shift().expanding(3).mean()).abs()).fillna(res["twin"])
    print(f"{len(nights)} main nights from {nights.id.nunique()} people; "
          f"{len(res)} nights with 3+ consecutive nights before them, from {res.id.nunique()} people\n")
    print(f"Measured time to fall asleep: median {res.latency.median():.0f} min, mean {res.latency.mean():.0f} min")
    print(f"Twin's predicted time to fall asleep: median {res.twin_latency.median():.0f} min, "
          f"mean {res.twin_latency.mean():.0f} min\n")
    print("Error in predicted fall-asleep time (minutes)   mean   median")
    for k, label in [("twin", "Raw model (Twin before this fix)"), ("plus15", "Bedtime + 15 min"),
                     ("own_mean", "Bedtime + your own average so far"), ("personal", "Raw model + average-miss offset (old app)"),
                     ("old", "Usual + model's extra delay (removed)"),
                     ("hybrid", "Twin now: your own usual (median)")]:
        print(f"  {label:44s} {res[k].mean():5.1f}  {res[k].median():6.0f}")
    print("\nBy how much earlier than usual you went to bed (Twin's mean error, own-average baseline):")
    for lo, hi, label in [(-9, -0.5, "later than usual"), (-0.5, 0.5, "within 30 min of usual"),
                          (0.5, 1.5, "0.5-1.5 h earlier"), (1.5, 9, "over 1.5 h earlier")]:
        g = res[(res.early > lo) & (res.early <= hi)]
        if len(g):
            print(f"  {label:24s} n={len(g):3d}  Twin {g.twin.mean():4.0f}  own average {g.own_mean.mean():4.0f}  "
                  f"hybrid {g.hybrid.mean():4.0f}  measured latency {g.latency.mean():3.0f}  Twin latency {g.twin_latency.mean():3.0f}")
    print("\nWhere the old model added a delay (an earlier bedtime than usual) and where it did not:")
    for label, g in [("usual bedtime", res[res.extra <= 0]), ("model adds delay", res[res.extra > 0])]:
        print(f"  {label:18s} n={len(g):3d}  Twin {g.hybrid.mean():4.1f}  own average {g.own_mean.mean():4.1f}  "
              f"bedtime+15 {g.plus15.mean():4.1f}  old method {g.old.mean():4.1f}  measured latency {g.latency.mean():3.0f}")
    res.to_csv(Path(folder) / "twin_validation.csv", index=False)
    return res


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data/fitbit")
