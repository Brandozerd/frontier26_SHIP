"""Twin engine: one model (Skeldon23 from the `circadian` package).

The model has a body clock (driven by light) and sleep pressure H. It falls asleep when
H rises above an upper threshold and wakes when H drops below a lower one; both thresholds
move with the body clock. We force it to follow the user's real sleep log, then ask
"what if you went to bed at X tonight?".

Not medical advice: population-average parameters, assumed light levels.
"""
import numpy as np
from circadian.models import CircadianModel, Skeldon23

DT = 0.1  # hours per step
DAY_LUX, EVENING_LUX = 1000.0, 150.0  # shortcut: assumed light, upgrade to user-entered light later


# Calibrated so a regular 23:00-07:00 sleeper is predicted to fall asleep ~22:50 and wake ~07:00
# under the assumed light above (defaults put sleep onset ~2h late). Recalibrate when light is measured.
PARAMS = dict(Skeldon23().parameters, tauc=24.0, H0=14.0, mu=20.5)


def new_model():
    return Skeldon23(dict(PARAMS))


def awake_lux(hour_of_day):
    return DAY_LUX if 7 <= hour_of_day < 19 else EVENING_LUX


def _thresholds(m, state):
    x, xc = state[0], state[1]
    C = (m.c20 + m.alpha21 * xc + m.alpha22 * x
         + m.beta21 * xc * xc + m.beta22 * xc * x + m.beta23 * x * x)
    base = m.H0 + m.ca * C
    return base + 0.5 * m.Delta, base - 0.5 * m.Delta  # fall-asleep, wake-up


MORNING_OUT_LUX = 5000.0  # outdoors, even overcast, in the first hour after waking


def _step(m, state, t, asleep, bright=False):
    m.current_sleep_state = 1.0 if asleep else 0.0
    lux = 0.0 if asleep else MORNING_OUT_LUX if bright else awake_lux(t % 24)
    return CircadianModel.step_rk4(m, t, state, np.array(lux), DT)  # base RK4, no auto switching


def asleep_mask(nights, hours):
    """nights: list of (bed, wake) clock hours per day, e.g. (23.5, 7) or (1, 9). Day 0 starts at midnight."""
    mask = np.zeros(int(hours / DT), dtype=bool)
    for d, (bed, wake) in enumerate(nights):
        start = d * 24 + bed + (24 if bed < 12 else 0)  # bed before noon = after midnight
        end = (d + 1) * 24 + wake
        mask[int(start / DT):int(end / DT)] = True
    return mask


def simulate(nights, burn_in_days=14, outside=None):
    """Run the model through the sleep log. Returns (model, final state, end time in hours, trace).
    `outside`: per logged night, True if you got outside light in the hour after that morning's wake."""
    avg_bed = float(np.mean([(b - 24 if b >= 12 else b) for b, _ in nights])) % 24
    avg_wake = float(np.mean([w for _, w in nights]))
    log = [(avg_bed, avg_wake)] * burn_in_days + list(nights)
    hours = 24 * (len(log) + 1)
    mask = asleep_mask(log, hours)
    bright = np.zeros_like(mask)
    for d, out in enumerate(outside or []):
        if out:
            w = (burn_in_days + d + 1) * 24 + nights[d][1]
            bright[int(w / DT):int((w + 1) / DT)] = True
    m = new_model()
    state = m._default_initial_condition.copy()
    trace = []
    t_end = 24 * len(log) + log[-1][1]  # stop at the last real wake-up
    for i in range(int(t_end / DT)):
        t = i * DT
        state = _step(m, state, t, mask[i], bright[i])
        trace.append((t, state.copy(), bool(mask[i])))
    return m, state, t_end, trace[burn_in_days * int(24 / DT):]


# Melatonin onset is read off the body-temperature low. The package's 7 h put a regular 11 pm sleeper's
# onset at 8 pm, 3 h before sleep; measured onset is about 2 h before sleep in older teens and young
# adults (Sletten 2010: 1.85-1.98 h; Crowley 2014: 2.05-2.17 h at 15 to 18+). 6 h matches that.
CBT_TO_DLMO = 6.0


def dlmo_hours(m, trace):
    """Clock times of predicted melatonin onset (CBT min - CBT_TO_DLMO)."""
    xs = np.array([s[0] for _, s, _ in trace])
    ts = np.array([t for t, _, _ in trace])
    out = []
    for i in range(1, len(xs) - 1):
        if xs[i] < xs[i - 1] and xs[i] <= xs[i + 1]:
            out.append((ts[i] - CBT_TO_DLMO) % 24)
    return out


def what_if(m, state, t_end, bedtime, max_hours=16):
    """Stay up until `bedtime` (clock hour, next night), then lie in the dark.
    Returns dict: minutes to fall asleep, clock time of natural wake, hours slept."""
    t = t_end
    target = t_end + ((bedtime - t_end % 24) % 24)
    while t < target:
        state = _step(m, state, t, asleep=False); t += DT
    in_bed, asleep_at = t, None
    while t < in_bed + max_hours:
        up, down = _thresholds(m, state)
        if asleep_at is None and state[3] >= up:
            asleep_at = t
        if asleep_at is not None and state[3] <= down:
            return {"bed": bedtime, "latency_min": round((asleep_at - in_bed) * 60),
                    "wake": round(t % 24, 2), "slept_h": round(t - asleep_at, 2)}
        state = _step(m, state, t, asleep=asleep_at is not None)
        if asleep_at is None:  # lying awake in the dark
            m.current_sleep_state = 0.0
        t += DT
    return {"bed": bedtime, "latency_min": None, "wake": None, "slept_h": None}


def evening(h):
    """Clock hour on an evening scale, so 0.5 (12:30 am) sorts after 23.5."""
    return h + 24 if h < 12 else h


def run_days(m, state, t_end, days, light):
    """Continue from `t_end` through upcoming nights `days` [(bed, wake), ...] with `light(t)` lux while awake.
    Returns (state, end time, trace)."""
    base = int(t_end // 24)
    spans = [((base + k) * 24 + evening(bed), (base + k + 1) * 24 + wake) for k, (bed, wake) in enumerate(days)]
    t, trace = t_end, []
    while t < spans[-1][1]:
        asleep = any(a <= t < b for a, b in spans)
        m.current_sleep_state = 1.0 if asleep else 0.0
        state = CircadianModel.step_rk4(m, t, state, np.array(0.0 if asleep else light(t)), DT)
        trace.append((t, state.copy(), asleep))
        t += DT
    return state, t, trace


def run_span(m, state, t0, t1, light, asleep, trace=None):
    """Step from t0 to t1, awake under `light(t)` lux or asleep in the dark. Returns (state, t)."""
    t = t0
    while t < t1:
        m.current_sleep_state = 1.0 if asleep else 0.0
        state = CircadianModel.step_rk4(m, t, state, np.array(0.0 if asleep else light(t)), DT)
        if trace is not None:
            trace.append((t, state.copy(), asleep))
        t += DT
    return state, t


def margin(m, state):
    """How far sleep pressure is below the fall-asleep threshold: the model's own measure of alertness."""
    up, _ = _thresholds(m, state)
    return float(up - state[3])


def day_after(m, state, t_end, asleep, wake, hours=17.0, light=None):
    """From the state at `t_end`, stay up until `asleep` (clock hour, tonight), sleep until `wake`, then
    record alertness every half hour for `hours`. Returns [(clock hour, margin), ...] and the final state."""
    light = light or (lambda t: awake_lux(t % 24))
    base = int(t_end // 24)
    a = base * 24 + evening(asleep)
    if a <= t_end:
        a = t_end + DT
    w = (base + 1) * 24 + wake
    state, t = run_span(m, state, t_end, a, light, False)
    state, t = run_span(m, state, t, w, None, True)
    out = []
    for k in range(int(hours * 2) + 1):
        out.append((round((wake + k / 2) % 24, 2), margin(m, state)))
        state, t = run_span(m, state, t, t + 0.5, light, False)
    return out, state


def fmt(h):
    return "--" if h is None else f"{int(h) % 24:02d}:{int(round((h % 1) * 60)) % 60:02d}"


if __name__ == "__main__":
    import sys, json, copy
    nights = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else [(23, 7)] * 7
    m, state, t_end, trace = simulate(nights)
    d = dlmo_hours(m, trace)
    print("Predicted melatonin onset (last 3 days):", ", ".join(fmt(x) for x in d[-3:]))
    print(f"{'bed':>5} {'fall asleep':>12} {'wake':>6} {'slept':>6}")
    for bed in [20, 21, 22, 23, 0, 1, 2]:
        r = what_if(copy.deepcopy(m), state.copy(), t_end, bed)
        lat = "--" if r["latency_min"] is None else f"{r['latency_min']} min"
        print(f"{fmt(bed):>5} {lat:>12} {fmt(r['wake']):>6} {str(r['slept_h'] or '--'):>6}")
