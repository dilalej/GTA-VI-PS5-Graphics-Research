#!/usr/bin/env python3
"""Edge-based temporal aliasing audit for the FSR4 base-PS5 captures.

Measures, on coherent background edges only:
  - 10-90% crossing position and width per rendered frame (subpixel)
  - position error after global-motion compensation (edge crawl / shimmer)
  - width / contrast modulation
  - double-edge count and a directed ghost shift between consecutive frames
  - thin dark lines (cables) separately from step edges (roof, posts)

No console access, no writes outside the output directory. Read-only on the clips.

Usage:
  python3 edge_temporal.py --video <clip.webm> --out <dir> [--label NAME]
"""
import argparse
import csv
import json
import math
import os
import sys
import time

import cv2
import numpy as np

cv2.setNumThreads(3)

# Background-only mask (character and HUD excluded). Full-res 1920x1088 coordinates.
MASK_BOXES = [
    (60, 120, 520, 1000),    # left: roof, poles, cables, trees
    (1200, 120, 1860, 1000), # right: cables, trees, sign gantry
    (520, 120, 1200, 330),   # sky band above the character's head
]


def make_mask(h, w):
    m = np.zeros((h, w), np.uint8)
    sx, sy = w / 1920.0, h / 1088.0
    for x0, y0, x1, y1 in MASK_BOXES:
        m[int(y0 * sy):int(y1 * sy), int(x0 * sx):int(x1 * sx)] = 255
    return m


def duplicate_or_static(prev_small, cur_small, mask_small):
    """Mean absolute difference on the masked background, 0-255 luma."""
    d = cv2.absdiff(prev_small, cur_small)
    vals = d[mask_small > 0]
    return float(vals.mean()) if vals.size else 0.0


def estimate_motion(prev_small, cur_small, mask_small):
    """Global affine prev -> cur at half resolution. Returns (M2x3 full-res, inlier_frac, resid, speed_px_s, dt)."""
    p = cv2.goodFeaturesToTrack(prev_small, maxCorners=500, qualityLevel=0.01, minDistance=7, mask=mask_small)
    if p is None or len(p) < 25:
        return None
    v, st, _ = cv2.calcOpticalFlowPyrLK(prev_small, cur_small, p, None, winSize=(21, 21), maxLevel=3)
    back, st2, _ = cv2.calcOpticalFlowPyrLK(cur_small, prev_small, v, None, winSize=(21, 21), maxLevel=3)
    good = (st.ravel() > 0) & (st2.ravel() > 0) & (np.linalg.norm(back - p, axis=2).ravel() < 0.7)
    a = p[good].reshape(-1, 2)
    b = v[good].reshape(-1, 2)
    if len(a) < 20:
        return None
    M, inl = cv2.estimateAffinePartial2D(a, b, method=cv2.RANSAC, ransacReprojThreshold=1.2)
    if M is None:
        return None
    inl = inl.ravel() > 0
    if inl.sum() < 20:
        return None
    # full-res matrix: linear part unchanged, translation * 2
    Mf = M.copy()
    Mf[:, 2] *= 2.0
    disp = np.linalg.norm(b[inl] - a[inl], axis=1) * 2.0
    resid = float(np.median(np.linalg.norm(cv2.transform(a[inl][None, :, :], M)[0] - b[inl], axis=1)) * 2.0)
    return Mf, float(inl.mean()), resid, float(np.median(disp))


def sample_profile(gray, x, y, nx, ny, across=6.0, step=0.25, along=5.0):
    ss = np.arange(-across, across + step * 0.5, step, dtype=np.float32)
    us = np.arange(-along, along + 1.0, 1.0, dtype=np.float32)
    mx = x + ss[None, :] * nx + us[:, None] * (-ny)
    my = y + ss[None, :] * ny + us[:, None] * nx
    patch = cv2.remap(gray, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    return ss, np.median(patch, axis=0)


def crossings(ss, p, level):
    s = p - level
    out = []
    for i in range(len(p) - 1):
        if s[i] == 0 or s[i] * s[i + 1] < 0:
            f = -s[i] / (s[i + 1] - s[i] + 1e-12)
            out.append(float(ss[i] + f * (ss[i + 1] - ss[i])))
    return out


def gradient_peaks(ss, p):
    """Significant peaks of |dI/ds|: one for a clean step, two for a line or a double edge."""
    d = np.abs(np.gradient(p, ss))
    if d.size < 3 or d.max() <= 0:
        return []
    thr = 0.25 * float(d.max())
    raw = []
    for i in range(1, len(d) - 1):
        if d[i] >= d[i - 1] and d[i] > d[i + 1] and d[i] >= thr:
            den = d[i - 1] - 2.0 * d[i] + d[i + 1]
            off = 0.5 * (d[i - 1] - d[i + 1]) / den if abs(den) > 1e-9 else 0.0
            raw.append((float(ss[i] + off * (ss[1] - ss[0])), float(d[i])))
    raw.sort(key=lambda z: z[1], reverse=True)
    kept = []
    for x, v in raw:
        if all(abs(x - kx) >= 0.9 for kx, _ in kept):
            kept.append((x, v))
    kept.sort()
    return kept


def measure(ss, p):
    """Return subpixel edge position (px, + = along normal), width, amplitude, kind."""
    p = cv2.GaussianBlur(p.reshape(1, -1), (0, 0), 1.2).ravel()
    peaks = gradient_peaks(ss, p)
    lo, hi = np.percentile(p, [10, 90])
    amp = float(hi - lo)
    if amp < 2.0:
        return None
    mid = (lo + hi) * 0.5
    c50 = crossings(ss, p, mid)
    if not c50:
        return None
    c = min(c50, key=abs)
    k = int(np.argmin(np.abs(ss - c)))
    slope = p[min(k + 1, len(p) - 1)] - p[max(k - 1, 0)]
    if slope >= 0:
        l10, l90 = lo + 0.1 * amp, lo + 0.9 * amp
    else:
        l10, l90 = hi - 0.1 * amp, hi - 0.9 * amp
    c10 = crossings(ss, p, l10)
    c90 = crossings(ss, p, l90)
    s10 = min(c10, key=lambda z: abs(z - c)) if c10 else np.nan
    s90 = min(c90, key=lambda z: abs(z - c)) if c90 else np.nan
    width = abs(s90 - s10) if np.isfinite(s10) and np.isfinite(s90) else np.nan
    n50 = len(c50)
    overshoot = max(0.0, (float(p.max()) - hi) / amp, (lo - float(p.min())) / amp)

    left = float(np.median(p[:4]))
    right = float(np.median(p[-4:]))
    edge_diff = abs(right - left) / amp
    kind = "other"
    if n50 >= 2 and edge_diff < 0.35:
        kind = "line"
        base = 0.5 * (left + right)
        wgt = np.abs(p - base)
        i = np.where(wgt > 0.30 * wgt.max())[0]
        if i.size:
            c = float(np.sum(ss[i] * wgt[i]) / (np.sum(wgt[i]) + 1e-9))
    elif n50 == 1:
        kind = "step"
    peak_ratio = (peaks[1][1] / peaks[0][1]) if len(peaks) >= 2 else 0.0
    peak_sep = abs(peaks[1][0] - peaks[0][0]) if len(peaks) >= 2 else 0.0
    if kind == "line" and len(peaks) >= 2:
        width = peak_sep  # distance between the two gradient peaks of the dark line
    return {
        "pos": float(c), "width": float(width) if np.isfinite(width) else None,
        "amp": amp, "n50": int(n50), "overshoot": float(overshoot),
        "kind": kind, "edge_diff": float(edge_diff),
        "npeaks": len(peaks), "peak_ratio": float(peak_ratio), "peak_sep": float(peak_sep),
    }


def detect_probes(gray, mask, max_probes=120, min_dist=11):
    gs = cv2.GaussianBlur(gray, (0, 0), 0.8)
    dx = cv2.Sobel(gs, cv2.CV_32F, 1, 0, ksize=3)
    dy = cv2.Sobel(gs, cv2.CV_32F, 0, 1, ksize=3)
    Jxx = cv2.boxFilter(dx * dx, -1, (5, 5))
    Jyy = cv2.boxFilter(dy * dy, -1, (5, 5))
    Jxy = cv2.boxFilter(dx * dy, -1, (5, 5))
    den = Jxx + Jyy + 1e-6
    coher = np.sqrt((Jxx - Jyy) ** 2 + 4.0 * Jxy * Jxy) / den
    grad = np.sqrt(den)
    m = mask > 0
    if not np.any(m):
        return []
    thr = max(8.0, float(np.percentile(grad[m], 65)))
    cand = m & (coher > 0.80) & (grad > thr)
    # local maximum of gradient
    gmax = cv2.dilate(grad, np.ones((5, 5), np.uint8))
    cand &= grad >= gmax * 0.999
    ys, xs = np.where(cand)
    if not len(ys):
        return []
    order = np.argsort(grad[ys, xs])[::-1]
    kept = []
    for idx in order:
        if len(kept) >= max_probes:
            break
        x, y = int(xs[idx]), int(ys[idx])
        if all((x - kx) ** 2 + (y - ky) ** 2 >= min_dist ** 2 for kx, ky, _, _ in kept):
            nx, ny = float(dx[y, x]), float(dy[y, x])
            n = math.hypot(nx, ny)
            if n < 1e-6:
                continue
            kept.append((x, y, nx / n, ny / n))
    return kept


def predict_point(M, x, y):
    v = M @ np.array([x, y, 1.0], dtype=np.float64)
    return float(v[0]), float(v[1])


def predict_normal(M, nx, ny):
    A = M[:, :2]
    try:
        B = np.linalg.inv(A).T
    except np.linalg.LinAlgError:
        return nx, ny
    v = B @ np.array([nx, ny], dtype=np.float64)
    n = math.hypot(v[0], v[1])
    if n < 1e-9:
        return nx, ny
    return float(v[0] / n), float(v[1] / n)


def compare_profiles(ss, p0, p1):
    r0 = float(np.sqrt(np.mean((p1 - p0) ** 2)))
    best_r, best_d = r0, 0.0
    for d in np.arange(-2.0, 2.01, 0.20):
        q = np.interp(ss - d, ss, p0)
        r = float(np.sqrt(np.mean((p1 - q) ** 2)))
        if r < best_r:
            best_r, best_d = r, float(d)
    gain = (r0 - best_r) / (r0 + 1e-9)
    return best_d, r0, best_r, gain


def median_filter3(a):
    if len(a) < 3:
        return np.asarray(a, dtype=np.float64)
    out = np.array(a, dtype=np.float64)
    out[1:-1] = np.median(np.vstack([a[:-2], a[1:-1], a[2:]]), axis=0)
    return out


class Track:
    __slots__ = ("tid", "x", "y", "nx", "ny", "t0", "last_t", "samples", "prev_p",
                 "prev_ss", "kind", "misses", "speed")

    def __init__(self, tid, x, y, nx, ny, t, kind, prof, ss, speed):
        self.tid = tid
        self.x, self.y, self.nx, self.ny = x, y, nx, ny
        self.t0 = t
        self.last_t = t
        self.samples = []
        self.prev_p = prof
        self.prev_ss = ss
        self.kind = kind
        self.misses = 0
        self.speed = speed


def process(video, outdir, label, start=None, end=None, max_probes=120, debug=False):
    cap = cv2.VideoCapture(video)
    if not cap.isOpened():
        raise SystemExit("cannot open " + video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 59.94
    nframes = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    mask = make_mask(h, w)
    small_w, small_h = 960, 544
    mask_small = cv2.resize(mask, (small_w, small_h), interpolation=cv2.INTER_NEAREST)

    prev_gray = prev_small = None
    prev_t = None
    last_unique_t = None
    next_tid = 1
    tracks = []
    finished = []
    interval_rows = []
    frame_index = -1
    kept_frames = 0
    start_time = time.time()

    while True:
        ok, frame = cap.read()
        if not ok:
            break
        frame_index += 1
        t = frame_index / fps
        if start is not None and t < start:
            continue
        if end is not None and t > end:
            break
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).astype(np.float32)
        small = cv2.resize(gray, (small_w, small_h), interpolation=cv2.INTER_AREA).astype(np.uint8)
        if prev_gray is None:
            prev_gray, prev_small, prev_t = gray, small, t
            continue
        if start is not None and t < start:
            prev_gray, prev_small, prev_t = gray, small, t
            continue
        mad = duplicate_or_static(prev_small, small, mask_small)
        # True time since the last unique frame: the capture is 59.94 fps and duplicate frames sit
        # between renders. Using the previous capture frame would understate the speed after a hold.
        is_unique = mad > 0.8
        dt = t - (last_unique_t if last_unique_t is not None else prev_t)
        if dt <= 0:
            continue
        if is_unique:
            last_unique_t = t
        mot = estimate_motion(prev_small, small, mask_small)
        if mot is None:
            prev_gray, prev_small, prev_t = gray, small, t
            continue
        Mf, inl, resid, disp = mot
        speed = disp / dt  # full-res px per second
        # Reject duplicate / static captures and unreliable tracking. Moving content only.
        if speed < 10.0 or inl < 0.50 or resid > 1.5:
            prev_gray, prev_small, prev_t = gray, small, t
            continue
        kept_frames += 1

        # 1. predict active tracks, measure their profile in the current frame
        active = []
        for tr in tracks:
            px, py = predict_point(Mf, tr.x, tr.y)
            nx, ny = predict_normal(Mf, tr.nx, tr.ny)
            if px < 8 or py < 8 or px > w - 9 or py > h - 9:
                tr.misses += 1
                continue
            ss, prof = sample_profile(gray, px, py, nx, ny)
            m = measure(ss, prof)
            if m is None or (m["kind"] == "other") or m["amp"] < 2.5:
                tr.misses += 1
                continue
            # a step stays a step; a line stays a line (one reclassification allowed)
            if tr.kind != m["kind"] and len(tr.samples) > 2:
                tr.misses += 1
                continue
            ghost_d, r0, rb, gain = compare_profiles(tr.prev_ss, tr.prev_p, prof)
            ex = px + m["pos"] * nx
            ey = py + m["pos"] * ny
            tr.samples.append({
                "t": t, "speed": speed, "c": m["pos"], "width": m["width"], "amp": m["amp"],
                "n50": m["n50"], "npeaks": m["npeaks"], "peak_ratio": m["peak_ratio"],
                "peak_sep": m["peak_sep"], "kind": m["kind"], "ghost_shift": ghost_d,
                "ghost_gain": gain, "prof_rms": r0, "rel_rms": r0 / (m["amp"] + 1e-6),
                "resid": resid, "inl": inl,
            })
            tr.x, tr.y, tr.nx, tr.ny = ex, ey, nx, ny
            tr.last_t = t
            tr.prev_p, tr.prev_ss = prof, ss
            tr.misses = 0
            tr.kind = m["kind"] if len(tr.samples) <= 2 else tr.kind
            active.append(tr)

        # 2. new probes away from active tracks (cap the active set)
        room = max(0, max_probes - len(active))
        probes = detect_probes(gray, mask, max_probes=room) if room else []
        for x, y, nx, ny in probes:
            if any((x - tr.x) ** 2 + (y - tr.y) ** 2 < 10 ** 2 for tr in active):
                continue
            ss, prof = sample_profile(gray, x, y, nx, ny)
            m = measure(ss, prof)
            if m is None or m["kind"] == "other" or m["amp"] < 2.5:
                continue
            ex = x + m["pos"] * nx
            ey = y + m["pos"] * ny
            tr = Track(next_tid, ex, ey, nx, ny, t, m["kind"], prof, ss, speed)
            next_tid += 1
            tr.samples.append({
                "t": t, "speed": speed, "c": m["pos"], "width": m["width"], "amp": m["amp"],
                "n50": m["n50"], "npeaks": m["npeaks"], "peak_ratio": m["peak_ratio"],
                "peak_sep": m["peak_sep"], "kind": m["kind"], "ghost_shift": 0.0,
                "ghost_gain": 0.0, "prof_rms": 0.0, "rel_rms": 0.0, "resid": resid, "inl": inl,
            })
            active.append(tr)

        # 3. retire old / lost tracks
        still = []
        for tr in active:
            if tr.misses >= 2 or (t - tr.last_t) > 0.25:
                finished.append(tr)
            else:
                still.append(tr)
        tracks = still

        # 4. per-interval aggregate (common-mode removed across tracks measured this frame)
        cs = [s["c"] for tr in active for s in tr.samples if s["t"] == t]
        common = float(np.median(cs)) if cs else 0.0
        loc = [s["c"] - common for tr in active for s in tr.samples if s["t"] == t]
        widths = [s["width"] for tr in active for s in tr.samples if s["t"] == t and s["width"]]
        amps = [s["amp"] for tr in active for s in tr.samples if s["t"] == t]
        n50 = [s["n50"] for tr in active for s in tr.samples if s["t"] == t]
        npeaks = [s["npeaks"] for tr in active for s in tr.samples if s["t"] == t]
        peak_seps = [s["peak_sep"] for tr in active for s in tr.samples if s["t"] == t]
        peak_ratios = [s["peak_ratio"] for tr in active for s in tr.samples if s["t"] == t]
        kinds = [s["kind"] for tr in active for s in tr.samples if s["t"] == t]
        ghosts = [s for tr in active for s in tr.samples if s["t"] == t and s["ghost_gain"] > 0]
        if loc:
            interval_rows.append({
                "t": round(t, 4), "dt": round(dt, 5), "speed": round(speed, 2),
                "inl": round(inl, 3), "resid": round(resid, 3), "n": len(loc),
                "common_px": round(common, 4),
                "abs_px": round(float(np.median(np.abs(loc))), 4),
                "width_med": round(float(np.median(widths)), 3) if widths else "",
                "amp_med": round(float(np.median(amps)), 2) if amps else "",
                "line_frac": round(float(np.mean([k == "line" for k in kinds])), 3),
                "double_frac": round(float(np.mean([
                    (n >= 4 and sep >= 1.5) if k == "line" else (n >= 2 and sep >= 1.5 and pr >= 0.35)
                    for n, k, sep, pr in zip(npeaks, kinds, peak_seps, peak_ratios)
                ])), 3),
                "ghost_rate": round(float(np.mean([abs(g["ghost_shift"]) >= 0.5 and g["ghost_gain"] >= 0.45 and g["rel_rms"] >= 0.06 for g in ghosts])), 3) if ghosts else "",
                "ghost_shift_med": round(float(np.median([g["ghost_shift"] for g in ghosts])), 3) if ghosts else "",
            })
        if debug and frame_index % 120 == 0:
            print(f"  t={t:6.2f} speed={speed:7.1f} tracks={len(tracks)} n={len(loc)} "
                  f"abs={interval_rows[-1]['abs_px'] if interval_rows else 0}", flush=True)

        prev_gray, prev_small, prev_t = gray, small, t

    for tr in tracks:
        finished.append(tr)
    cap.release()

    # -------- per-track metrics --------
    track_rows = []
    # common-mode per timestamp
    by_t = {}
    for tr in finished:
        for s in tr.samples:
            by_t.setdefault(s["t"], []).append(s["c"])
    common_by_t = {t: float(np.median(v)) for t, v in by_t.items()}
    for tr in finished:
        if len(tr.samples) < 4:
            continue
        ts = np.array([s["t"] for s in tr.samples])
        craw = np.array([s["c"] for s in tr.samples], dtype=np.float64)
        c = np.array([s["c"] - common_by_t[s["t"]] for s in tr.samples], dtype=np.float64)
        wid = np.array([s["width"] if s["width"] else np.nan for s in tr.samples], dtype=np.float64)
        amp = np.array([s["amp"] for s in tr.samples], dtype=np.float64)
        spd = float(np.median([s["speed"] for s in tr.samples]))
        smooth = median_filter3(c)
        hf = float(np.std(c - smooth)) if len(c) >= 5 else float("nan")
        d2 = np.diff(c, n=2)
        hf2 = float(np.std(d2) / math.sqrt(6.0)) if len(d2) >= 3 else float("nan")
        smooth_r = median_filter3(craw)
        hf_raw = float(np.std(craw - smooth_r)) if len(craw) >= 5 else float("nan")
        d2r = np.diff(craw, n=2)
        hf2_raw = float(np.std(d2r) / math.sqrt(6.0)) if len(d2r) >= 3 else float("nan")
        wv = wid[np.isfinite(wid)]
        width_cv = float(np.std(wv) / (np.mean(wv) + 1e-9)) if len(wv) >= 3 else float("nan")
        amp_cv = float(np.std(amp) / (np.mean(amp) + 1e-9))
        def is_double(s):
            if tr.kind == "line":
                return s["npeaks"] >= 4 and s["peak_sep"] >= 1.5
            return s["npeaks"] >= 2 and s["peak_sep"] >= 1.5 and s["peak_ratio"] >= 0.35
        double_hits = [s for s in tr.samples if is_double(s)]
        double_rate = float(len(double_hits)) / len(tr.samples)
        double_sep = float(np.median([s["peak_sep"] for s in double_hits])) if double_hits else 0.0
        ghost = [(s["ghost_shift"], s["ghost_gain"], s["rel_rms"]) for s in tr.samples if s["ghost_gain"] > 0]
        ghost_hit = [abs(d) >= 0.5 and g >= 0.45 and r >= 0.06 for d, g, r in ghost]
        ghost_rate = float(np.mean(ghost_hit)) if ghost else 0.0
        ghost_med = float(np.median([d for (d, g, r), hit in zip(ghost, ghost_hit) if hit])) if any(ghost_hit) else 0.0
        drift = float(np.polyfit(ts - ts[0], c, 1)[0]) if len(ts) >= 5 else 0.0
        track_rows.append({
            "tid": tr.tid, "kind": tr.kind, "n": len(tr.samples),
            "speed": round(spd, 2), "duration": round(float(ts[-1] - ts[0]), 3),
            "pos_std": round(float(np.std(c)), 4), "hf_jitter": round(hf, 4) if np.isfinite(hf) else "",
            "hf_d2": round(hf2, 4) if np.isfinite(hf2) else "",
            "pos_std_raw": round(float(np.std(craw)), 4),
            "hf_jitter_raw": round(hf_raw, 4) if np.isfinite(hf_raw) else "",
            "hf_d2_raw": round(hf2_raw, 4) if np.isfinite(hf2_raw) else "",
            "width_cv": round(width_cv, 4) if np.isfinite(width_cv) else "",
            "amp_cv": round(amp_cv, 4), "double_rate": round(double_rate, 3),
            "double_sep_px": round(double_sep, 3),
            "ghost_rate": round(ghost_rate, 3), "ghost_shift_med": round(ghost_med, 3),
            "drift_px_s": round(drift, 3),
            "amp_med": round(float(np.median(amp)), 2),
            "width_med": round(float(np.nanmedian(wid)), 3) if np.any(np.isfinite(wid)) else "",
        })

    # -------- aggregate by speed bin, kind --------
    bins = [(10, 45), (45, 90), (90, 180), (180, 360), (360, 720), (720, 1e9)]
    agg = {}
    for lo, hi in bins:
        key = f"{lo}-{hi if hi < 1e9 else 'inf'}"
        agg[key] = {}
        for kind in ("step", "line"):
            rows = [r for r in track_rows if r["kind"] == kind and lo <= r["speed"] < hi]
            if not rows:
                continue
            def q(name):
                vals = [r[name] for r in rows if r[name] != "" and r[name] is not None]
                if not vals:
                    return None
                return [round(float(np.percentile(vals, p)), 4) for p in (10, 50, 90)]
            agg[key][kind] = {
                "tracks": len(rows),
                "n_samples": int(sum(r["n"] for r in rows)),
                "pos_std": q("pos_std"),
                "pos_std_raw": q("pos_std_raw"),
                "hf_jitter": q("hf_jitter"),
                "hf_d2": q("hf_d2"),
                "hf_jitter_raw": q("hf_jitter_raw"),
                "hf_d2_raw": q("hf_d2_raw"),
                "width_cv": q("width_cv"),
                "amp_cv": q("amp_cv"),
                "double_rate": q("double_rate"),
                "double_sep_px": q("double_sep_px"),
                "ghost_rate": q("ghost_rate"),
                "ghost_shift_med": q("ghost_shift_med"),
            }

    # per-interval temporal high-frequency index (median |m_i - m_{i-1}|)
    temporal = {}
    if interval_rows:
        order = sorted(interval_rows, key=lambda r: r["t"])
        for lo, hi in bins:
            vals = [r["abs_px"] for r in order if lo <= r["speed"] < hi]
            if len(vals) >= 4:
                d = np.abs(np.diff(vals))
                temporal[f"{lo}-{hi if hi < 1e9 else 'inf'}"] = {
                    "intervals": len(vals),
                    "median_abs_px": round(float(np.median(vals)), 4),
                    "median_delta_px": round(float(np.median(d)), 4),
                    "p90_delta_px": round(float(np.percentile(d, 90)), 4),
                }

    meta = {
        "video": os.path.basename(video), "label": label,
        "width": w, "height": h, "fps_capture": round(fps, 4), "frames_decoded": frame_index + 1,
        "moving_unique_frames": kept_frames, "intervals": len(interval_rows),
        "tracks_total": len(finished), "tracks_used": len(track_rows),
        "runtime_s": round(time.time() - start_time, 1),
        "mask_boxes": MASK_BOXES,
        "notes": "HDR PQ decoded to 8-bit BGR by OpenCV; metrics are relative, not calibrated photometry.",
    }
    os.makedirs(outdir, exist_ok=True)
    base = os.path.join(outdir, label)
    with open(base + "_intervals.csv", "w", newline="") as f:
        if interval_rows:
            wr = csv.DictWriter(f, fieldnames=list(interval_rows[0].keys()))
            wr.writeheader()
            wr.writerows(interval_rows)
    with open(base + "_tracks.csv", "w", newline="") as f:
        if track_rows:
            wr = csv.DictWriter(f, fieldnames=list(track_rows[0].keys()))
            wr.writeheader()
            wr.writerows(track_rows)
    with open(base + ".json", "w") as f:
        json.dump({"meta": meta, "aggregate": agg, "temporal": temporal,
                   "tracks": track_rows}, f, indent=1)
    print(json.dumps({"meta": meta, "aggregate": agg, "temporal": temporal}, indent=1))
    return meta, agg, temporal, track_rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--label", default=None)
    ap.add_argument("--start", type=float, default=None)
    ap.add_argument("--end", type=float, default=None)
    ap.add_argument("--max-probes", type=int, default=120)
    ap.add_argument("--debug", action="store_true")
    a = ap.parse_args()
    label = a.label or os.path.splitext(os.path.basename(a.video))[0]
    process(a.video, a.out, label, a.start, a.end, a.max_probes, a.debug)


if __name__ == "__main__":
    main()
