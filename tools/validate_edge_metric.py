#!/usr/bin/env python3
"""Synthetic validation of the edge metric used by edge_temporal.py.

Known subpixel step edges, thin dark lines and a 1.2 px ghost are fed to the same
measure()/compare_profiles() code. Reports recovered error, not a video result.
"""
import json
import math

import numpy as np

from edge_temporal import measure, compare_profiles

SS = np.arange(-6.0, 6.001, 0.25, dtype=np.float32)
RNG = np.random.default_rng(20261210)


def step_profile(center, sigma, amp=100.0, base=20.0):
    p = 0.5 * (1.0 + np.vectorize(math.erf)((SS - center) / (math.sqrt(2.0) * sigma)))
    return base + amp * p


def line_profile(center, sigma, amp=60.0, base=100.0):
    return base - amp * np.exp(-((SS - center) ** 2) / (2.0 * sigma * sigma))


def add_noise(p, sigma):
    return p + RNG.normal(0.0, sigma, size=p.shape)


def main():
    out = {"tests": []}

    # 1. Step edge: position and 10-90 width.
    pos_err, wid_err, ok = [], [], 0
    for _ in range(300):
        c0 = RNG.uniform(-0.5, 0.5)
        sig = RNG.uniform(0.6, 1.6)
        p = add_noise(step_profile(c0, sig), RNG.uniform(0.0, 1.5))
        m = measure(SS, p)
        if m is None or m["kind"] != "step":
            continue
        ok += 1
        pos_err.append(abs(m["pos"] - c0))
        true_w = 2.0 * 1.2815515655446004 * sig
        wid_err.append(abs(m["width"] - true_w) / true_w)
    out["tests"].append({
        "name": "step_position_width", "n": ok,
        "pos_mae_px": round(float(np.mean(pos_err)), 4),
        "pos_p95_px": round(float(np.percentile(pos_err, 95)), 4),
        "width_rel_mae": round(float(np.mean(wid_err)), 4),
        "pass": bool(ok > 250 and np.mean(pos_err) < 0.10 and np.mean(wid_err) < 0.10),
    })

    # 2. Thin dark line on a bright background.
    pos_err, wid_err, kind_bad, ok = [], [], 0, 0
    for _ in range(300):
        c0 = RNG.uniform(-0.5, 0.5)
        sig = RNG.uniform(0.45, 1.0)
        p = add_noise(line_profile(c0, sig), RNG.uniform(0.0, 1.2))
        m = measure(SS, p)
        if m is None:
            continue
        if m["kind"] != "line":
            kind_bad += 1
            continue
        ok += 1
        pos_err.append(abs(m["pos"] - c0))
        true_w = 2.0 * sig  # distance between the two gradient peaks of a Gaussian dip
        wid_err.append(abs(m["width"] - true_w) / true_w)
    out["tests"].append({
        "name": "thin_line_center_width", "n": ok, "wrong_kind": kind_bad,
        "pos_mae_px": round(float(np.mean(pos_err)), 4),
        "pos_p95_px": round(float(np.percentile(pos_err, 95)), 4),
        "width_rel_mae": round(float(np.mean(wid_err)), 4),
        "pass": bool(ok > 250 and kind_bad < 10 and np.mean(pos_err) < 0.12 and np.mean(wid_err) < 0.15),
    })

    # 3. Directed double edge: a 60/40 mix of two step edges 2.0 px apart.
    # Sensitivity limit measured separately: a 30% secondary edge at 2 px is not resolved.
    p0 = step_profile(0.0, 0.7)
    p1 = 0.60 * step_profile(0.0, 0.7) + 0.40 * step_profile(2.0, 0.7)
    m = measure(SS, p1)
    out["tests"].append({
        "name": "double_edge_60_40_2p0", "npeaks": None if m is None else m["npeaks"],
        "peak_ratio": None if m is None else round(float(m["peak_ratio"]), 3),
        "peak_sep_px": None if m is None else round(float(m["peak_sep"]), 3),
        "kind": None if m is None else m["kind"],
        "pass": bool(m is not None and m["npeaks"] >= 2 and m["peak_ratio"] > 0.2),
    })
    d, r0, rb, gain = compare_profiles(SS, p0, p1)
    out["tests"][-1]["shift_probe_px"] = round(float(d), 3)
    out["tests"][-1]["shift_gain"] = round(float(gain), 3)

    # 4. Known frame-to-frame jitter, sampled at a fixed prediction point.
    true = 0.15 * np.sin(2.0 * np.pi * np.arange(40) / 7.0)
    meas = []
    for c0 in true:
        p = add_noise(step_profile(c0, 0.9), 0.8)
        m = measure(SS, p)
        meas.append(m["pos"] if m else np.nan)
    meas = np.array(meas)
    good = np.isfinite(meas)
    err = float(np.std(meas[good] - true[good]))
    out["tests"].append({
        "name": "known_jitter_0p15", "n": int(good.sum()),
        "true_std_px": round(float(np.std(true)), 4),
        "measured_std_px": round(float(np.std(meas[good])), 4),
        "residual_std_px": round(err, 4),
        "pass": bool(err < 0.04),
    })

    out["overall_pass"] = all(t["pass"] for t in out["tests"])
    print(json.dumps(out, indent=1))
    with open("results/metric_validation.json", "w") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
