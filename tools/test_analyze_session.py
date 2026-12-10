#!/usr/bin/env python3
"""Synthetic tests for tools/analyze_session.py.

Run:
  python3 tools/test_analyze_session.py -v
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import analyze_session as A


def chain(
    block="S3_stu4",
    phase="ready",
    gpu=4.50,
    taa=3.30,
    gpu_n=8,
    taa_n=8,
    jitter="BOTH FLIPPED (the default)",
    jx=0.1,
    jy=-0.2,
    resets=0,
):
    if gpu_n == 0:
        gpu_part = (
            "GPU (no timestamps) 0.00 ms min 0.00 ms avg (0 blocks)"
        )
    else:
        gpu_part = (
            f"GPU {gpu:.2f} ms min {gpu:.2f} ms avg ({gpu_n} blocks)"
        )
    return (
        f"15 s: chain {block} ({phase}) render 1920x1080 output 3840x2160 "
        f"| applies 450, inserted 450, skipped: not ready 0, other images 0, "
        f"no room 0 | history resets {resets} | totals: inserted 450 of 450, "
        f"not ready 0, other images 0, no room 0, not in the buffer 0, "
        f"layout bad 0 | blocks built 450, build fails 0, images refused 0, "
        f"chain builds 1 | block 987 words, {gpu_part}, "
        f"TAA {taa:.2f} ms ({taa_n}) | marker 450 of 450, fence 100 of 100 | "
        f"jitter in the UBO {jx:+.4f} {jy:+.4f} ({jitter}) | "
        f"live render switches 1 (same-size resets 0), "
        f"render at launch 3840x2160"
    )


def skip(state="RUN", skipped=0, still=0):
    marker = "experimental" if state == "SKIP" else "the default"
    return (
        f"15 s TAA skip: Game TAA under FSR4 = {state} ({marker}) | "
        f"frames with the TAA's dispatches skipped {skipped} "
        f"({skipped} dispatch packets), frames with our block where the TAA "
        f"still ran because its words did not pass the list {still} | "
        f"in all: {skipped} frames, {skipped} packets, {still} not passed"
    )


def pacing(fps=33.0, mode="40 LOCK", game=40, limiter=40.0):
    return (
        f"15 s pacing: real {fps:.2f} fps (450 applies in 15.30 s; "
        f"{fps:.2f} by the game's 450 flips) | mode {mode} | "
        f"game frame rate {game} (0 = free) | limiter {limiter:.2f} fps "
        f"(2 vblanks a frame) | output 59.94 Hz"
    )


def phase(label="BOTH FLIPPED (the default)"):
    return (
        "jitter phase: apply 1 | before: counter 1 (mod 14) "
        "jitter +0.10000 +0.20000 | after: counter 2 (mod 14) "
        "jitter -0.10000 -0.20000 | +0x190: 00000000 00000000 "
        f"00000000 00000000 | block inserted, UBO jitter +0.1 +0.2 ({label})"
    )


def window(
    taa="RUN",
    fps=33.0,
    gpu=4.50,
    taa_ms=3.30,
    skipped=0,
    still=0,
    jitter="BOTH FLIPPED (the default)",
    jx=0.1,
    jy=-0.2,
    gpu_n=8,
    taa_n=8,
    include_pacing=True,
    mode="40 LOCK",
    game=40,
    limiter=40.0,
):
    lines = [
        chain(
            gpu=gpu,
            taa=taa_ms,
            gpu_n=gpu_n,
            taa_n=taa_n,
            jitter=jitter,
            jx=jx,
            jy=jy,
        ),
        "15 s TAA: the game's TAA on the GPU 3.28 ms min 3.30 ms avg "
        "(8 blocks: upscaler start -> block head) | upscaler start -> "
        "block end 7.90 ms avg | timestamps in front of the upscaler: "
        "123, 456 in all",
        skip(state=taa, skipped=skipped, still=still),
        "15 s shape: known (2: 240x135 + 320x180) on 450 frames | "
        "other on 0 (last 0 dispatches, extra 0x0, first at apply 0) | "
        "blocks held for the shape 0, history resets on return 0 | "
        "SKIP patched 450 | flips 450, applies 450",
        phase(label=jitter),
    ]
    if include_pacing:
        lines.append(
            pacing(fps=fps, mode=mode, game=game, limiter=limiter)
        )
    return "\n".join(lines)


def log(*windows):
    return "\n".join(windows)


CADENCE = {
    "slope": -0.01278,
    "r": -0.886,
    "ref_fps": 40.0,
    "source": "synthetic",
}


class TestSessionAnalysis(unittest.TestCase):
    def test_valid_abba_comparison(self):
        text = log(
            window(taa="RUN", fps=33.0),
            window(taa="SKIP", fps=37.0, taa_ms=0.0, skipped=450),
            window(taa="SKIP", fps=37.2, taa_ms=0.0, skipped=450),
            window(taa="RUN", fps=33.2),
            window(taa="RUN", fps=33.5),
            window(taa="SKIP", fps=36.5, taa_ms=0.0, skipped=450),
            window(taa="SKIP", fps=36.7, taa_ms=0.0, skipped=450),
            window(taa="RUN", fps=33.7),
        )
        windows, cells, comparisons = A.analyze_text(
            text, cadence=CADENCE
        )
        self.assertEqual(len(windows), 8)
        self.assertEqual(len(cells), 8)
        self.assertEqual(len(comparisons), 1)
        comp = comparisons[0]
        self.assertEqual(comp.variable, "taa_state")
        self.assertEqual(comp.a_value, "RUN")
        self.assertEqual(comp.b_value, "SKIP")
        self.assertEqual(comp.n_blocks, 2)
        self.assertEqual(comp.n_valid_pairs, 4)
        self.assertAlmostEqual(comp.delta_fps, 3.5, places=2)
        self.assertAlmostEqual(comp.fps_sd, 0.577, places=2)
        self.assertAlmostEqual(comp.delta_chain_ms, 0.0, places=2)
        self.assertAlmostEqual(comp.delta_taa_ms, -3.3, places=2)
        self.assertEqual(comp.status, "ok")

    def test_two_window_cells_and_mixed_protocols(self):
        # 004: 30 s cells = two 15 s windows each, A A B B B B A A.
        # 003: 20 s cells = one 15 s window each, A B B A.
        text = log(
            window(taa="RUN", fps=33.0),
            window(taa="RUN", fps=33.2),
            window(taa="SKIP", fps=37.0, taa_ms=0.0, skipped=450),
            window(taa="SKIP", fps=37.2, taa_ms=0.0, skipped=450),
            window(taa="SKIP", fps=37.1, taa_ms=0.0, skipped=450),
            window(taa="SKIP", fps=37.3, taa_ms=0.0, skipped=450),
            window(taa="RUN", fps=33.1),
            window(taa="RUN", fps=33.3),
            window(
                taa="SKIP",
                fps=33.0,
                taa_ms=0.0,
                skipped=450,
                jitter="BOTH FLIPPED (the default)",
            ),
            window(
                taa="SKIP",
                fps=33.2,
                taa_ms=0.0,
                skipped=450,
                jitter="GAME: as the game holds it",
                jx=-0.1,
                jy=0.2,
            ),
            window(
                taa="SKIP",
                fps=33.1,
                taa_ms=0.0,
                skipped=450,
                jitter="GAME: as the game holds it",
                jx=-0.1,
                jy=0.2,
            ),
            window(
                taa="SKIP",
                fps=33.3,
                taa_ms=0.0,
                skipped=450,
                jitter="BOTH FLIPPED (the default)",
            ),
        )
        _, cells, comparisons = A.analyze_text(text, cadence=CADENCE)
        self.assertEqual(len(cells), 8)
        self.assertEqual(cells[0].n_windows, 2)
        self.assertEqual(cells[4].n_windows, 1)
        self.assertEqual(len(comparisons), 2)
        taa_comp = next(c for c in comparisons if c.variable == "taa_state")
        jitter_comp = next(
            c for c in comparisons if c.variable == "jitter_label"
        )
        self.assertEqual(taa_comp.n_blocks, 1)
        self.assertAlmostEqual(taa_comp.delta_fps, 4.0, places=2)
        self.assertEqual(jitter_comp.n_blocks, 1)

    def test_skip_with_zero_skipped_frames_is_invalid(self):
        text = log(
            window(taa="RUN", fps=33.0),
            window(taa="SKIP", fps=33.0, taa_ms=0.0, skipped=0),
            window(taa="SKIP", fps=33.0, taa_ms=0.0, skipped=0),
            window(taa="RUN", fps=33.0),
        )
        _, cells, comparisons = A.analyze_text(text, cadence=CADENCE)
        self.assertEqual(len(comparisons), 1)
        comp = comparisons[0]
        self.assertEqual(comp.status, "invalid")
        self.assertIn("0 skipped frames", " ".join(comp.reasons))
        self.assertTrue(
            any("0 skipped frames" in e for c in cells for e in c.errors)
        )

    def test_jitter_ubo_not_changing_is_invalid(self):
        text = log(
            window(
                taa="SKIP",
                fps=33.0,
                taa_ms=0.0,
                skipped=450,
                jitter="BOTH FLIPPED (the default)",
                jx=0.1,
                jy=-0.2,
            ),
            window(
                taa="SKIP",
                fps=33.0,
                taa_ms=0.0,
                skipped=450,
                jitter="GAME: as the game holds it",
                jx=0.1,
                jy=-0.2,
            ),
            window(
                taa="SKIP",
                fps=33.0,
                taa_ms=0.0,
                skipped=450,
                jitter="GAME: as the game holds it",
                jx=0.1,
                jy=-0.2,
            ),
            window(
                taa="SKIP",
                fps=33.0,
                taa_ms=0.0,
                skipped=450,
                jitter="BOTH FLIPPED (the default)",
                jx=0.1,
                jy=-0.2,
            ),
        )
        motion = {
            name: {
                "bins": {
                    "12-25": {"HF_residual": [0.4, 0.50, 0.6], "n": 50},
                    "25-60": {"HF_residual": [0.5, 0.60, 0.7], "n": 40},
                }
            }
            for name in ("a1.webm", "a2.webm", "b1.webm", "b2.webm")
        }
        _, _, comparisons = A.analyze_text(
            text,
            motion=motion,
            clip_map={
                "C01": "a1.webm",
                "C02": "b1.webm",
                "C03": "b2.webm",
                "C04": "a2.webm",
            },
            cadence=CADENCE,
        )
        comp = comparisons[0]
        self.assertEqual(comp.status, "invalid")
        self.assertIn(
            "UBO values do not change", " ".join(comp.reasons)
        )

    def test_mode_change_is_invalid(self):
        text = log(
            window(taa="RUN", fps=33.0, mode="40 LOCK", game=40, limiter=40.0),
            window(taa="SKIP", fps=33.0, taa_ms=0.0, skipped=450, mode="30 LOCK", game=30, limiter=30.0),
            window(taa="SKIP", fps=33.0, taa_ms=0.0, skipped=450, mode="30 LOCK", game=30, limiter=30.0),
            window(taa="RUN", fps=33.0, mode="40 LOCK", game=40, limiter=40.0),
        )
        _, _, comparisons = A.analyze_text(text, cadence=CADENCE)
        self.assertEqual(len(comparisons), 1)
        comp = comparisons[0]
        self.assertEqual(comp.status, "invalid")
        self.assertIn("mode changed", " ".join(comp.reasons))

    def test_missing_pacing_line_names_the_cell(self):
        text = log(
            window(taa="RUN", fps=33.0),
            window(
                taa="SKIP",
                fps=37.0,
                taa_ms=0.0,
                skipped=450,
                include_pacing=False,
            ),
            window(taa="SKIP", fps=37.2, taa_ms=0.0, skipped=450),
            window(taa="RUN", fps=33.2),
        )
        _, cells, comparisons = A.analyze_text(text, cadence=CADENCE)
        self.assertEqual(comparisons, [])
        c02 = next(c for c in cells if c.cell_id == "C02")
        self.assertIn("missing pacing line", " ".join(c02.errors))
        self.assertEqual(c02.status, "invalid")

    def test_broken_abba_order_is_reported(self):
        text = log(
            window(taa="RUN", fps=33.0),
            window(taa="SKIP", fps=37.0, taa_ms=0.0, skipped=450),
            window(taa="RUN", fps=33.1),
            window(taa="SKIP", fps=37.1, taa_ms=0.0, skipped=450),
        )
        _, cells, comparisons = A.analyze_text(text, cadence=CADENCE)
        self.assertEqual(comparisons, [])
        for cell in cells:
            self.assertEqual(cell.status, "ok")
            self.assertIn("no complete A B B A block", cell.unpaired_reason)

    def test_double_variable_is_invalid(self):
        text = log(
            window(taa="RUN", fps=33.0, jitter="BOTH FLIPPED (the default)"),
            window(
                taa="SKIP",
                fps=37.0,
                taa_ms=0.0,
                skipped=450,
                jitter="GAME: as the game holds it",
                jx=-0.1,
                jy=0.2,
            ),
            window(
                taa="SKIP",
                fps=37.2,
                taa_ms=0.0,
                skipped=450,
                jitter="GAME: as the game holds it",
                jx=-0.1,
                jy=0.2,
            ),
            window(taa="RUN", fps=33.2, jitter="BOTH FLIPPED (the default)"),
        )
        _, _, comparisons = A.analyze_text(text, cadence=CADENCE)
        self.assertEqual(len(comparisons), 1)
        comp = comparisons[0]
        self.assertEqual(comp.status, "invalid")
        self.assertIn("double variable", " ".join(comp.reasons))

    def test_jitter_motion_comparison(self):
        text = log(
            window(
                taa="SKIP",
                fps=33.0,
                taa_ms=0.0,
                skipped=450,
                jitter="BOTH FLIPPED (the default)",
                jx=0.1,
                jy=-0.2,
            ),
            window(
                taa="SKIP",
                fps=33.2,
                taa_ms=0.0,
                skipped=450,
                jitter="GAME: as the game holds it",
                jx=-0.1,
                jy=0.2,
            ),
            window(
                taa="SKIP",
                fps=33.1,
                taa_ms=0.0,
                skipped=450,
                jitter="GAME: as the game holds it",
                jx=-0.1,
                jy=0.2,
            ),
            window(
                taa="SKIP",
                fps=33.3,
                taa_ms=0.0,
                skipped=450,
                jitter="BOTH FLIPPED (the default)",
                jx=0.1,
                jy=-0.2,
            ),
        )
        motion = {
            "a1.webm": {
                "bins": {
                    "12-25": {"HF_residual": [0.4, 0.50, 0.6], "n": 50},
                    "25-60": {"HF_residual": [0.5, 0.60, 0.7], "n": 40},
                }
            },
            "b1.webm": {
                "bins": {
                    "12-25": {"HF_residual": [0.35, 0.45, 0.55], "n": 50},
                    "25-60": {"HF_residual": [0.45, 0.54, 0.65], "n": 40},
                }
            },
            "a2.webm": {
                "bins": {
                    "12-25": {"HF_residual": [0.42, 0.52, 0.62], "n": 50},
                    "25-60": {"HF_residual": [0.52, 0.62, 0.72], "n": 40},
                }
            },
            "b2.webm": {
                "bins": {
                    "12-25": {"HF_residual": [0.37, 0.47, 0.57], "n": 50},
                    "25-60": {"HF_residual": [0.47, 0.56, 0.67], "n": 40},
                }
            },
        }
        clip_map = {
            "C01": "a1.webm",
            "C02": "b1.webm",
            "C03": "b2.webm",
            "C04": "a2.webm",
        }
        _, _, comparisons = A.analyze_text(
            text,
            motion=motion,
            clip_map=clip_map,
            cadence=CADENCE,
        )
        self.assertEqual(len(comparisons), 1)
        comp = comparisons[0]
        self.assertEqual(comp.variable, "jitter_label")
        self.assertEqual(comp.a_value, "BOTH FLIPPED")
        self.assertEqual(comp.b_value, "GAME")
        self.assertEqual(comp.status, "ok")
        self.assertAlmostEqual(comp.delta_resid_12_25_pct, -9.8, places=1)
        self.assertAlmostEqual(comp.delta_resid_25_60_pct, -9.84, places=1)
        self.assertIsNotNone(comp.cadence_adjusted_delta_12_25_pct)

    def test_jitter_cadence_delta_is_non_conclusive(self):
        text = log(
            window(
                taa="SKIP",
                fps=33.0,
                taa_ms=0.0,
                skipped=450,
                jitter="BOTH FLIPPED (the default)",
            ),
            window(
                taa="SKIP",
                fps=35.0,
                taa_ms=0.0,
                skipped=450,
                jitter="GAME: as the game holds it",
                jx=-0.1,
                jy=0.2,
            ),
            window(
                taa="SKIP",
                fps=35.1,
                taa_ms=0.0,
                skipped=450,
                jitter="GAME: as the game holds it",
                jx=-0.1,
                jy=0.2,
            ),
            window(
                taa="SKIP",
                fps=33.1,
                taa_ms=0.0,
                skipped=450,
                jitter="BOTH FLIPPED (the default)",
            ),
        )
        motion = {
            name: {
                "bins": {
                    "12-25": {"HF_residual": [0.4, 0.50, 0.6], "n": 50},
                    "25-60": {"HF_residual": [0.5, 0.60, 0.7], "n": 40},
                }
            }
            for name in ("a1.webm", "a2.webm", "b1.webm", "b2.webm")
        }
        _, _, comparisons = A.analyze_text(
            text,
            motion=motion,
            clip_map={
                "C01": "a1.webm",
                "C02": "b1.webm",
                "C03": "b2.webm",
                "C04": "a2.webm",
            },
            cadence=CADENCE,
        )
        comp = comparisons[0]
        self.assertEqual(comp.status, "non-conclusive")
        self.assertIn("cadence delta", " ".join(comp.reasons))

    def test_missing_chain_cost_is_not_zero(self):
        text = log(
            window(taa="RUN", fps=33.0, gpu_n=0, taa_n=0),
            window(
                taa="SKIP",
                fps=37.0,
                gpu_n=0,
                taa_n=0,
                skipped=450,
            ),
            window(
                taa="SKIP",
                fps=37.2,
                gpu_n=0,
                taa_n=0,
                skipped=450,
            ),
            window(taa="RUN", fps=33.2, gpu_n=0, taa_n=0),
        )
        _, _, comparisons = A.analyze_text(text, cadence=CADENCE)
        comp = comparisons[0]
        self.assertEqual(comp.status, "non-conclusive")
        self.assertIn("chain GPU cost missing", " ".join(comp.reasons))
        self.assertIsNone(comp.chain_a)


if __name__ == "__main__":
    unittest.main()
