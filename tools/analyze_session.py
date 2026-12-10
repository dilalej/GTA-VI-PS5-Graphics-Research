#!/usr/bin/env python3
"""Analyze one SKIP TAA / jitter A/B console session from the payload log.

The script reads the `15 s: chain`, `15 s TAA skip` and `15 s pacing: real`
lines, groups consecutive 15 s windows into cells, finds ABBA blocks, and
writes a CSV plus a Markdown report. It never talks to a console.

Motion clips are optional. When `--videos` is given, the script runs the
existing `tools/analyze_motion.py` on a temporary `videos/` folder and reads
the `12-25` and `25-60` residual bins. A precomputed motion JSON can be passed
with `--motion-json` instead.

Cell clips are mapped with `--clip-map` (CSV: cell_id,clip) or by naming a clip
`C01.webm`, `C02.webm`, and so on. Missing inputs are reported with the cell
name; the script does not invent values.

Usage:
  python3 tools/analyze_session.py --log session.txt --out-dir session-out
  python3 tools/analyze_session.py --log session.txt --out-dir session-out \
      --videos capture-data/videos --clip-map session-out/clips.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import statistics
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


# ---------------------------------------------------------------------------
# Log parsing
# ---------------------------------------------------------------------------

CHAIN_HEADER = re.compile(
    r"15 s: chain (?P<block>\S+) \((?P<phase>[^)]*)\) "
    r"render (?P<rw>\d+)x(?P<rh>\d+) output (?P<ow>\d+)x(?P<oh>\d+)"
)
CHAIN_COUNTERS = re.compile(
    r"applies (?P<applies>\d+), inserted (?P<inserted>\d+), "
    r"skipped: not ready (?P<not_ready>\d+), other images (?P<other>\d+), "
    r"no room (?P<no_room>\d+)"
)
CHAIN_GPU = re.compile(
    r"block (?P<words>\d+) words, GPU (?P<no_ts>\(no timestamps\) )?"
    r"(?P<gpu>[\d.]+) ms min (?P<gpu_min>[\d.]+) ms avg "
    r"\((?P<gpu_n>\d+) blocks\), TAA (?P<taa>[\d.]+) ms \((?P<taa_n>\d+)\)"
)
CHAIN_RESETS = re.compile(r"history resets (?P<resets>\d+)")
CHAIN_JITTER = re.compile(
    r"^([+-]?[\d.]+) ([+-]?[\d.]+) \((.*)\)$"
)

SKIP_LINE = re.compile(
    r"15 s TAA skip: Game TAA under FSR4 = (?P<state>SKIP|RUN)"
    r"(?: \([^)]*\))? \| frames with the TAA's dispatches skipped "
    r"(?P<skipped>\d+) \((?P<packets>\d+) dispatch packets\), "
    r"frames with our block where the TAA still ran because its words did "
    r"not pass the list (?P<still>\d+) \| in all: (?P<total_frames>\d+) "
    r"frames, (?P<total_packets>\d+) packets, (?P<total_not>\d+) not passed"
)

PACING_LINE = re.compile(
    r"15 s pacing: real (?P<fps>[\d.]+) fps "
    r"\((?P<applies>\d+) applies in (?P<seconds>[\d.]+) s; "
    r"(?P<by_flips>[\d.]+) by the game's (?P<flips>\d+) flips\) \| "
    r"mode (?P<mode>.+?) \| game frame rate (?P<game_fps>\d+) "
    r"\(0 = free\) \| limiter (?P<limiter>[\d.]+) fps "
    r"\((?P<vblanks>\d+) vblanks? a frame(?P<held>, 30 held at 120 Hz)?\) "
    r"\| output (?P<output>[\d.]+) Hz"
)

TAA_LINE = re.compile(
    r"15 s TAA: the game's TAA on the GPU (?:\(no pair\) )?"
    r"(?P<head>[\d.]+) ms min (?P<head_min>[\d.]+) ms avg "
    r"\((?P<head_n>\d+) blocks: upscaler start -> block head\) \| "
    r"upscaler start -> block end (?P<total>[\d.]+) ms avg"
)

SHAPE_LINE = re.compile(r"15 s shape: .*?\| SKIP patched (?P<patched>\d+)")


@dataclass
class Window:
    """One 15 s telemetry window."""

    index: int
    line_no: int
    chain: dict[str, Any] | None = None
    skip: dict[str, Any] | None = None
    pacing: dict[str, Any] | None = None
    taa: dict[str, Any] | None = None
    shape: dict[str, Any] | None = None
    errors: list[str] = field(default_factory=list)


def _normalize_jitter_label(label: str | None) -> str | None:
    if not label:
        return label
    label = label.strip()
    if label.startswith("BOTH FLIPPED"):
        return "BOTH FLIPPED"
    if label.startswith("GAME"):
        return "GAME"
    return label


def parse_chain(line: str, errors: list[str]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    m = CHAIN_HEADER.search(line)
    if not m:
        errors.append("chain header not parsed")
        return out
    out["block"] = m.group("block")
    phase = m.group("phase").strip()
    out["phase"] = phase.split(",")[0].strip()
    out["dead"] = "OFF for the session" in phase
    out["render_w"] = int(m.group("rw"))
    out["render_h"] = int(m.group("rh"))
    out["out_w"] = int(m.group("ow"))
    out["out_h"] = int(m.group("oh"))

    m = CHAIN_COUNTERS.search(line)
    if m:
        for key in ("applies", "inserted", "not_ready", "other", "no_room"):
            out[key] = int(m.group(key))
    else:
        errors.append("chain counters not parsed")

    m = CHAIN_RESETS.search(line)
    out["history_resets"] = int(m.group("resets")) if m else None
    if m is None:
        errors.append("history resets not parsed")

    m = CHAIN_GPU.search(line)
    if m:
        out["block_words"] = int(m.group("words"))
        out["gpu_n"] = int(m.group("gpu_n"))
        out["gpu_no_ts"] = bool(m.group("no_ts"))
        out["gpu_ms"] = (
            None
            if out["gpu_no_ts"] or out["gpu_n"] == 0
            else float(m.group("gpu"))
        )
        out["gpu_min_ms"] = (
            None
            if out["gpu_no_ts"] or out["gpu_n"] == 0
            else float(m.group("gpu_min"))
        )
        out["taa_n"] = int(m.group("taa_n"))
        out["taa_ms"] = (
            None if out["taa_n"] == 0 else float(m.group("taa"))
        )
    else:
        errors.append("chain GPU/TAA cost not parsed")
        out["gpu_ms"] = None
        out["taa_ms"] = None
        out["gpu_n"] = 0
        out["taa_n"] = 0

    marker = " | jitter in the UBO "
    if marker in line:
        segment = line.split(marker, 1)[1]
        segment = segment.split(" | ", 1)[0].strip()
        m = CHAIN_JITTER.match(segment)
        if m:
            out["jitter_x"] = float(m.group(1))
            out["jitter_y"] = float(m.group(2))
            out["jitter_label"] = _normalize_jitter_label(m.group(3))
        else:
            errors.append("jitter UBO not parsed")
    else:
        errors.append("jitter UBO line not found")

    return out


def parse_skip(line: str, errors: list[str]) -> dict[str, Any]:
    m = SKIP_LINE.search(line)
    if not m:
        errors.append("TAA skip line not parsed")
        return {}
    return {
        "state": m.group("state"),
        "skipped_frames": int(m.group("skipped")),
        "skipped_packets": int(m.group("packets")),
        "still_ran_frames": int(m.group("still")),
        "total_frames": int(m.group("total_frames")),
        "total_packets": int(m.group("total_packets")),
        "total_not_passed": int(m.group("total_not")),
    }


def parse_pacing(line: str, errors: list[str]) -> dict[str, Any]:
    m = PACING_LINE.search(line)
    if not m:
        errors.append("pacing line not parsed")
        return {}
    return {
        "real_fps": float(m.group("fps")),
        "applies": int(m.group("applies")),
        "seconds": float(m.group("seconds")),
        "fps_by_flips": float(m.group("by_flips")),
        "flips": int(m.group("flips")),
        "mode": m.group("mode").strip(),
        "game_fps": int(m.group("game_fps")),
        "limiter_fps": float(m.group("limiter")),
        "vblanks": int(m.group("vblanks")),
        "held_120": bool(m.group("held")),
        "output_hz": float(m.group("output")),
    }


def parse_taa(line: str, errors: list[str]) -> dict[str, Any]:
    m = TAA_LINE.search(line)
    if not m:
        errors.append("TAA cost line not parsed")
        return {}
    head_n = int(m.group("head_n"))
    return {
        "head_ms": float(m.group("head")),
        "head_min_ms": float(m.group("head_min")),
        "head_n": head_n,
        "total_ms": float(m.group("total")) if head_n > 0 else None,
    }


def parse_log(text: str) -> list[Window]:
    """Parse a payload log into 15 s windows.

    A window starts at a valid `15 s: chain ... render ... output ...` line.
    Lines that appear before the first chain line are ignored: they are boot
    output, not a measurement window.
    """

    windows: list[Window] = []
    current: Window | None = None

    for line_no, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if "15 s: chain " in line:
            parsed = parse_chain(line, [])
            if "block" in parsed and "render_w" in parsed:
                if current is not None:
                    windows.append(current)
                current = Window(index=len(windows) + 1, line_no=line_no)
                current.chain = parse_chain(line, current.errors)
                continue
            if current is not None:
                current.errors.append("malformed chain line")
            continue

        if current is None:
            continue

        if "15 s TAA skip: " in line:
            if current.skip is not None:
                current.errors.append("duplicate TAA skip line")
            else:
                current.skip = parse_skip(line, current.errors)
        elif "15 s pacing: real " in line:
            if current.pacing is not None:
                current.errors.append("duplicate pacing line")
            else:
                current.pacing = parse_pacing(line, current.errors)
        elif "15 s TAA: the game's TAA" in line:
            if current.taa is not None:
                current.errors.append("duplicate TAA cost line")
            else:
                current.taa = parse_taa(line, current.errors)
        elif "15 s shape: " in line:
            m = SHAPE_LINE.search(line)
            current.shape = {
                "skip_patched": int(m.group("patched")) if m else None
            }

    if current is not None:
        windows.append(current)
    return windows


# ---------------------------------------------------------------------------
# Cells
# ---------------------------------------------------------------------------


def _mean(values: Iterable[float | None]) -> float | None:
    clean = [v for v in values if v is not None and math.isfinite(v)]
    return statistics.fmean(clean) if clean else None


def _sd(values: Iterable[float | None]) -> float | None:
    clean = [v for v in values if v is not None and math.isfinite(v)]
    return statistics.stdev(clean) if len(clean) >= 2 else None


def _round(value: float | None, digits: int = 4) -> float | None:
    return None if value is None else round(value, digits)


def _state(window: Window) -> dict[str, Any]:
    chain = window.chain or {}
    skip = window.skip or {}
    pacing = window.pacing or {}
    return {
        "block": chain.get("block"),
        "phase": chain.get("phase"),
        "dead": chain.get("dead"),
        "render_w": chain.get("render_w"),
        "render_h": chain.get("render_h"),
        "out_w": chain.get("out_w"),
        "out_h": chain.get("out_h"),
        "pacing_mode": pacing.get("mode"),
        "game_fps": pacing.get("game_fps"),
        "limiter_fps": pacing.get("limiter_fps"),
        "output_hz": pacing.get("output_hz"),
        "taa_state": skip.get("state"),
        "jitter_label": chain.get("jitter_label"),
    }


def _mode_key(state: dict[str, Any]) -> tuple:
    return (
        state.get("block"),
        state.get("phase"),
        state.get("dead"),
        state.get("render_w"),
        state.get("render_h"),
        state.get("out_w"),
        state.get("out_h"),
        state.get("pacing_mode"),
        state.get("game_fps"),
        state.get("limiter_fps"),
        state.get("output_hz"),
    )


def _condition(state: dict[str, Any]) -> tuple:
    return (state.get("taa_state"), state.get("jitter_label"))


@dataclass
class Cell:
    cell_id: str
    windows: list[Window]
    state: dict[str, Any]
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    status: str = "ok"
    unpaired_reason: str | None = None
    motion: dict[str, Any] | None = None
    motion_error: str | None = None
    block_id: int | None = None

    # --- basic labels -----------------------------------------------------
    @property
    def block(self) -> str | None:
        return self.state.get("block")

    @property
    def taa_state(self) -> str | None:
        return self.state.get("taa_state")

    @property
    def jitter_label(self) -> str | None:
        return self.state.get("jitter_label")

    @property
    def pacing_mode(self) -> str | None:
        return self.state.get("pacing_mode")

    @property
    def mode_key(self) -> tuple:
        return _mode_key(self.state)

    @property
    def condition(self) -> tuple:
        return _condition(self.state)

    @property
    def mode_label(self) -> str:
        out = (
            f"{self.state.get('out_w')}x{self.state.get('out_h')}"
            if self.state.get("out_w")
            else "?"
        )
        return f"{self.block or '?'} {out} {self.pacing_mode or '?'}"

    # --- aggregates -------------------------------------------------------
    @property
    def n_windows(self) -> int:
        return len(self.windows)

    def _chain_values(self, key: str) -> list[float | None]:
        return [
            (w.chain or {}).get(key)
            for w in self.windows
            if w.chain is not None
        ]

    def _pacing_values(self, key: str) -> list[float | None]:
        return [
            (w.pacing or {}).get(key)
            for w in self.windows
            if w.pacing is not None
        ]

    @property
    def fps(self) -> float | None:
        return _mean(self._pacing_values("real_fps"))

    @property
    def fps_sd(self) -> float | None:
        return _sd(self._pacing_values("real_fps"))

    @property
    def chain_gpu_ms(self) -> float | None:
        return _mean(self._chain_values("gpu_ms"))

    @property
    def chain_gpu_sd(self) -> float | None:
        return _sd(self._chain_values("gpu_ms"))

    @property
    def taa_ms(self) -> float | None:
        return _mean(self._chain_values("taa_ms"))

    @property
    def taa_sd(self) -> float | None:
        return _sd(self._chain_values("taa_ms"))

    @property
    def taa_total_ms(self) -> float | None:
        return _mean(
            [
                (w.taa or {}).get("total_ms")
                for w in self.windows
                if w.taa is not None
            ]
        )

    @property
    def skipped_frames(self) -> int:
        return sum(
            int((w.skip or {}).get("skipped_frames") or 0)
            for w in self.windows
        )

    @property
    def skipped_packets(self) -> int:
        return sum(
            int((w.skip or {}).get("skipped_packets") or 0)
            for w in self.windows
        )

    @property
    def still_ran_frames(self) -> int:
        return sum(
            int((w.skip or {}).get("still_ran_frames") or 0)
            for w in self.windows
        )

    @property
    def still_ran_pct(self) -> float | None:
        denom = self.skipped_frames + self.still_ran_frames
        if denom == 0:
            return 0.0
        return 100.0 * self.still_ran_frames / denom

    @property
    def history_resets(self) -> int:
        return sum(
            int((w.chain or {}).get("history_resets") or 0)
            for w in self.windows
        )

    @property
    def jitter_ubo(self) -> tuple[float | None, float | None]:
        vals = [
            (
                (w.chain or {}).get("jitter_x"),
                (w.chain or {}).get("jitter_y"),
            )
            for w in self.windows
            if w.chain is not None
        ]
        vals = [(x, y) for x, y in vals if x is not None and y is not None]
        if not vals:
            return (None, None)
        return (
            round(statistics.fmean(v[0] for v in vals), 5),
            round(statistics.fmean(v[1] for v in vals), 5),
        )


def _make_cell(cell_id: str, windows: list[Window]) -> Cell:
    state = _state(windows[0])
    cell = Cell(cell_id=cell_id, windows=windows, state=state)

    for i, w in enumerate(windows, 1):
        prefix = f"window {i}: "
        cell.errors.extend(prefix + e for e in w.errors)
        if w.chain is None:
            cell.errors.append(prefix + "missing chain line")
        if w.skip is None:
            cell.errors.append(prefix + "missing TAA skip line")
        if w.pacing is None:
            cell.errors.append(prefix + "missing pacing line")

        if w.chain is not None:
            if w.chain.get("phase") not in (None, "ready"):
                cell.errors.append(
                    prefix + f"chain phase is {w.chain.get('phase')!r}"
                )
            if w.chain.get("dead"):
                cell.errors.append(prefix + "FSR4 chain is OFF for the session")
            if w.chain.get("gpu_ms") is None:
                cell.warnings.append(
                    prefix + "chain GPU cost unavailable (no timestamps)"
                )
            if w.chain.get("taa_ms") is None:
                cell.warnings.append(prefix + "chain TAA cost unavailable")
            if w.chain.get("jitter_label") is None:
                cell.warnings.append(prefix + "jitter UBO label missing")

        if (
            w.shape is not None
            and w.skip is not None
            and w.skip.get("state") == "SKIP"
            and w.shape.get("skip_patched") == 0
        ):
            cell.errors.append(prefix + "SKIP cell but SKIP patched is 0")

        if w.skip is not None:
            state_taa = w.skip.get("state")
            skipped = int(w.skip.get("skipped_frames") or 0)
            still = int(w.skip.get("still_ran_frames") or 0)
            denom = skipped + still
            still_pct = 100.0 * still / denom if denom else 0.0
            if state_taa == "SKIP":
                if skipped == 0:
                    cell.errors.append(
                        prefix + "SKIP cell but 0 skipped frames"
                    )
                if still_pct > 10.0:
                    cell.errors.append(
                        prefix
                        + f"SKIP cell but {still_pct:.1f}% of block frames "
                        "still ran the TAA"
                    )
                if (
                    w.chain is not None
                    and w.chain.get("taa_ms") is not None
                    and w.chain.get("taa_ms") > 0.5
                ):
                    cell.errors.append(
                        prefix
                        + f"SKIP cell but chain TAA cost is "
                        f"{w.chain.get('taa_ms'):.2f} ms"
                    )
            elif state_taa == "RUN" and skipped > 0:
                cell.errors.append(
                    prefix + f"RUN cell but {skipped} skipped frames"
                )

        if w.pacing is not None:
            if not w.pacing.get("real_fps"):
                cell.errors.append(prefix + "real FPS is zero or missing")

    cell.status = "invalid" if cell.errors else "ok"
    return cell


def build_cells(
    windows: list[Window], max_cell_windows: int = 4
) -> list[Cell]:
    """Split windows into cells, using ABBA blocks where the log allows it.

    The payload log has no explicit cell delimiter. A cell is therefore a run
    of identical 15 s windows. To avoid merging the two middle cells of an
    A B B A block, the script looks for four equal-size runs at the window
    level: k windows of A, k of B, k of B, k of A. It tries the largest k
    first (30 s cells = 2 windows) and falls back to smaller k (20 s cells =
    1 window). Leftover windows are grouped by state and marked unpaired.
    """

    if not windows:
        return []

    states = [_state(w) for w in windows]
    n = len(windows)
    block_at: dict[int, int] = {}
    used = [False] * n

    i = 0
    while i < n:
        found = False
        for k in range(max_cell_windows, 0, -1):
            if i + 4 * k > n:
                continue
            a = states[i]
            b = states[i + k]
            if a == b:
                continue
            if (
                all(states[j] == a for j in range(i, i + k))
                and all(states[j] == b for j in range(i + k, i + 2 * k))
                and all(states[j] == b for j in range(i + 2 * k, i + 3 * k))
                and all(states[j] == a for j in range(i + 3 * k, i + 4 * k))
            ):
                block_at[i] = k
                for j in range(i, i + 4 * k):
                    used[j] = True
                i += 4 * k
                found = True
                break
        if not found:
            i += 1

    cells: list[Cell] = []
    block_no = 0
    i = 0
    while i < n:
        if i in block_at:
            k = block_at[i]
            for part in range(4):
                chunk = windows[i + part * k : i + (part + 1) * k]
                cell = _make_cell(f"C{len(cells) + 1:02d}", chunk)
                cell.block_id = block_no
                cells.append(cell)
            block_no += 1
            i += 4 * k
        else:
            j = i + 1
            while j < n and not used[j] and states[j] == states[i]:
                j += 1
            cells.append(
                _make_cell(f"C{len(cells) + 1:02d}", windows[i:j])
            )
            i = j
    return cells


# ---------------------------------------------------------------------------
# ABBA matching
# ---------------------------------------------------------------------------


@dataclass
class PairDelta:
    pair_id: str
    a_cell: Cell
    b_cell: Cell
    delta_fps: float | None = None
    delta_chain_ms: float | None = None
    delta_taa_ms: float | None = None
    delta_resid_12_25_pct: float | None = None
    delta_resid_25_60_pct: float | None = None
    errors: list[str] = field(default_factory=list)


@dataclass
class Comparison:
    comparison_id: str
    mode_key: tuple
    mode_label: str
    variable: str
    a_value: str
    b_value: str
    a_condition: tuple | None = None
    b_condition: tuple | None = None
    blocks: list[list[Cell]] = field(default_factory=list)
    pairs: list[PairDelta] = field(default_factory=list)
    status: str = "ok"
    reasons: list[str] = field(default_factory=list)
    cadence: dict[str, Any] | None = None

    @property
    def cells_a(self) -> list[Cell]:
        if self.a_condition is None:
            return []
        return [
            c
            for block in self.blocks
            for c in block
            if c.condition == self.a_condition
        ]

    @property
    def cells_b(self) -> list[Cell]:
        if self.b_condition is None:
            return []
        return [
            c
            for block in self.blocks
            for c in block
            if c.condition == self.b_condition
        ]

    @property
    def n_blocks(self) -> int:
        return len(self.blocks)

    @property
    def n_valid_pairs(self) -> int:
        return sum(1 for p in self.pairs if not p.errors)

    @property
    def n_windows_a(self) -> int:
        return sum(c.n_windows for c in self.cells_a)

    @property
    def n_windows_b(self) -> int:
        return sum(c.n_windows for c in self.cells_b)

    @property
    def fps_a(self) -> float | None:
        return _mean(c.fps for c in self.cells_a)

    @property
    def fps_b(self) -> float | None:
        return _mean(c.fps for c in self.cells_b)

    @property
    def delta_fps(self) -> float | None:
        return _mean(p.delta_fps for p in self.pairs)

    @property
    def fps_sd(self) -> float | None:
        return _sd(p.delta_fps for p in self.pairs)

    @property
    def chain_a(self) -> float | None:
        return _mean(c.chain_gpu_ms for c in self.cells_a)

    @property
    def chain_b(self) -> float | None:
        return _mean(c.chain_gpu_ms for c in self.cells_b)

    @property
    def delta_chain_ms(self) -> float | None:
        return _mean(p.delta_chain_ms for p in self.pairs)

    @property
    def chain_sd(self) -> float | None:
        return _sd(p.delta_chain_ms for p in self.pairs)

    @property
    def taa_a(self) -> float | None:
        return _mean(c.taa_ms for c in self.cells_a)

    @property
    def taa_b(self) -> float | None:
        return _mean(c.taa_ms for c in self.cells_b)

    @property
    def delta_taa_ms(self) -> float | None:
        return _mean(p.delta_taa_ms for p in self.pairs)

    @property
    def taa_sd(self) -> float | None:
        return _sd(p.delta_taa_ms for p in self.pairs)

    @property
    def resid_12_25_a(self) -> float | None:
        return _mean(
            c.motion["bins"]["12-25"]["p50"]
            for c in self.cells_a
            if c.motion
            and c.motion.get("bins", {}).get("12-25", {}).get("p50")
            is not None
        )

    @property
    def resid_12_25_b(self) -> float | None:
        return _mean(
            c.motion["bins"]["12-25"]["p50"]
            for c in self.cells_b
            if c.motion
            and c.motion.get("bins", {}).get("12-25", {}).get("p50")
            is not None
        )

    @property
    def delta_resid_12_25_pct(self) -> float | None:
        return _mean(p.delta_resid_12_25_pct for p in self.pairs)

    @property
    def resid_12_25_sd(self) -> float | None:
        return _sd(p.delta_resid_12_25_pct for p in self.pairs)

    @property
    def resid_25_60_a(self) -> float | None:
        return _mean(
            c.motion["bins"]["25-60"]["p50"]
            for c in self.cells_a
            if c.motion
            and c.motion.get("bins", {}).get("25-60", {}).get("p50")
            is not None
        )

    @property
    def resid_25_60_b(self) -> float | None:
        return _mean(
            c.motion["bins"]["25-60"]["p50"]
            for c in self.cells_b
            if c.motion
            and c.motion.get("bins", {}).get("25-60", {}).get("p50")
            is not None
        )

    @property
    def delta_resid_25_60_pct(self) -> float | None:
        return _mean(p.delta_resid_25_60_pct for p in self.pairs)

    @property
    def resid_25_60_sd(self) -> float | None:
        return _sd(p.delta_resid_25_60_pct for p in self.pairs)

    @property
    def cadence_delta_fps(self) -> float | None:
        if self.fps_a is None or self.fps_b is None:
            return None
        return self.fps_b - self.fps_a

    @property
    def cadence_adjusted_delta_12_25_pct(self) -> float | None:
        return self._adjusted_delta("12-25")

    @property
    def cadence_adjusted_delta_25_60_pct(self) -> float | None:
        return self._adjusted_delta("25-60")

    def _adjusted_delta(self, bin_name: str) -> float | None:
        if not self.cadence or self.fps_a is None or self.fps_b is None:
            return None
        slope = self.cadence.get("slope")
        ref = self.cadence.get("ref_fps")
        if slope is None or ref is None:
            return None
        a = self.resid_12_25_a if bin_name == "12-25" else self.resid_25_60_a
        b = self.resid_12_25_b if bin_name == "12-25" else self.resid_25_60_b
        if a is None or b is None or a == 0:
            return None
        adj_a = a + slope * (ref - self.fps_a)
        adj_b = b + slope * (ref - self.fps_b)
        if adj_a == 0:
            return None
        return 100.0 * (adj_b - adj_a) / adj_a


def _orient_values(
    variable: str, cond_a: tuple, cond_b: tuple
) -> tuple[str, str]:
    if variable == "taa_state":
        values = [cond_a[0], cond_b[0]]
        if "RUN" in values and "SKIP" in values:
            return "RUN", "SKIP"
        return str(cond_a[0]), str(cond_b[0])
    if variable == "jitter_label":
        values = [cond_a[1], cond_b[1]]
        if "BOTH FLIPPED" in values:
            other = values[1] if values[0] == "BOTH FLIPPED" else values[0]
            return "BOTH FLIPPED", str(other)
        return str(cond_a[1]), str(cond_b[1])
    return str(cond_a), str(cond_b)


def _pair_block(block: list[Cell], a_value: str, b_value: str, variable: str):
    """Return adjacent (A, B) pairs inside one A B B A block."""
    def is_a(cell: Cell) -> bool:
        return (
            cell.taa_state == a_value
            if variable == "taa_state"
            else cell.jitter_label == a_value
        )

    if is_a(block[0]):
        return [(block[0], block[1]), (block[3], block[2])]
    return [(block[1], block[0]), (block[2], block[3])]


def _add_pair(comparison: Comparison, a_cell: Cell, b_cell: Cell) -> None:
    pair = PairDelta(
        pair_id=f"P{len(comparison.pairs) + 1:02d}",
        a_cell=a_cell,
        b_cell=b_cell,
    )
    if a_cell.status != "ok":
        pair.errors.append(f"{a_cell.cell_id} is invalid")
    if b_cell.status != "ok":
        pair.errors.append(f"{b_cell.cell_id} is invalid")

    if a_cell.fps is not None and b_cell.fps is not None:
        pair.delta_fps = b_cell.fps - a_cell.fps
    if a_cell.chain_gpu_ms is not None and b_cell.chain_gpu_ms is not None:
        pair.delta_chain_ms = b_cell.chain_gpu_ms - a_cell.chain_gpu_ms
    if a_cell.taa_ms is not None and b_cell.taa_ms is not None:
        pair.delta_taa_ms = b_cell.taa_ms - a_cell.taa_ms

    for bin_name, attr in (
        ("12-25", "delta_resid_12_25_pct"),
        ("25-60", "delta_resid_25_60_pct"),
    ):
        a_bin = (
            (a_cell.motion or {}).get("bins", {}).get(bin_name, {})
        )
        b_bin = (
            (b_cell.motion or {}).get("bins", {}).get(bin_name, {})
        )
        a_val = a_bin.get("p50")
        b_val = b_bin.get("p50")
        if a_val is not None and b_val is not None and a_val != 0:
            setattr(pair, attr, 100.0 * (b_val - a_val) / a_val)

    comparison.pairs.append(pair)


def find_comparisons(cells: list[Cell]) -> list[Comparison]:
    """Find A B B A blocks and merge repeated blocks by mode and variable."""

    # build_cells already segmented the log into candidate A B B A blocks.
    # Use those block ids instead of re-scanning across block boundaries.
    block_groups: dict[int, list[Cell]] = {}
    for cell in cells:
        if cell.block_id is not None:
            block_groups.setdefault(cell.block_id, []).append(cell)

    blocks: list[list[Cell]] = []
    used: set[str] = set()
    for block_id in sorted(block_groups):
        block = block_groups[block_id]
        if len(block) != 4:
            continue
        cond = [c.condition for c in block]
        if cond[0] == cond[3] and cond[1] == cond[2] and cond[0] != cond[1]:
            blocks.append(block)
            used.update(c.cell_id for c in block)

    comparisons: list[Comparison] = []
    by_key: dict[tuple, Comparison] = {}

    for block in blocks:
        cond_a, cond_b = block[0].condition, block[1].condition
        mode_keys = {c.mode_key for c in block}
        if len(mode_keys) != 1:
            comp = Comparison(
                comparison_id="",
                mode_key=block[0].mode_key,
                mode_label=block[0].mode_label,
                variable="mode",
                a_value=str(cond_a),
                b_value=str(cond_b),
                blocks=[block],
            )
            comp.reasons.append(
                "mode changed within the block: block, resolution, pacing "
                "or limiter differs"
            )
            comp.status = "invalid"
            comparisons.append(comp)
            continue
        diff = [
            name
            for name, idx in (("taa_state", 0), ("jitter_label", 1))
            if cond_a[idx] != cond_b[idx]
        ]
        if len(diff) != 1:
            variable = "+".join(diff) if diff else "none"
            comp = Comparison(
                comparison_id="",
                mode_key=block[0].mode_key,
                mode_label=block[0].mode_label,
                variable=variable,
                a_value=str(cond_a),
                b_value=str(cond_b),
                blocks=[block],
            )
            if len(diff) > 1:
                comp.reasons.append(
                    "double variable: " + ", ".join(diff)
                )
            else:
                comp.reasons.append("no variable changed")
            comp.status = "invalid"
            comparisons.append(comp)
            continue

        variable = diff[0]
        a_value, b_value = _orient_values(variable, cond_a, cond_b)
        if variable == "taa_state":
            a_condition = (a_value, cond_a[1])
            b_condition = (b_value, cond_b[1])
        else:
            a_condition = (cond_a[0], a_value)
            b_condition = (cond_b[0], b_value)
        key = (
            block[0].mode_key,
            variable,
            a_value,
            b_value,
            a_condition,
            b_condition,
        )
        if key not in by_key:
            comp = Comparison(
                comparison_id="",
                mode_key=block[0].mode_key,
                mode_label=block[0].mode_label,
                variable=variable,
                a_value=a_value,
                b_value=b_value,
                a_condition=a_condition,
                b_condition=b_condition,
            )
            by_key[key] = comp
            comparisons.append(comp)
        comp = by_key[key]
        comp.blocks.append(block)

    for idx, comp in enumerate(comparisons, 1):
        comp.comparison_id = f"CMP{idx:02d}"

    # Pair adjacent cells inside each block and attach pair deltas.
    for comp in comparisons:
        if comp.a_condition is None or comp.b_condition is None:
            continue
        for block in comp.blocks:
            for a_cell, b_cell in _pair_block(
                block, comp.a_value, comp.b_value, comp.variable
            ):
                _add_pair(comp, a_cell, b_cell)

    # Mark cells that no ABBA block used.
    for cell in cells:
        if cell.cell_id not in used:
            cell.unpaired_reason = (
                "unpaired: no complete A B B A block "
                "(order broken, warm-up, or mode changed)"
            )

    return comparisons


# ---------------------------------------------------------------------------
# Motion and cadence
# ---------------------------------------------------------------------------


def load_motion_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise ValueError(f"{path} is not a motion JSON object")
    return data


def load_clip_map(path: Path) -> dict[str, str]:
    mapping: dict[str, str] = {}
    with path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames or "cell_id" not in reader.fieldnames:
            raise ValueError(
                f"{path}: expected columns cell_id,clip"
            )
        if "clip" not in reader.fieldnames:
            raise ValueError(
                f"{path}: expected columns cell_id,clip"
            )
        for row in reader:
            cell_id = (row.get("cell_id") or "").strip()
            clip = (row.get("clip") or "").strip()
            if cell_id and clip:
                mapping[cell_id] = clip
    return mapping


def _motion_bin(data: dict[str, Any], name: str) -> dict[str, Any] | None:
    bins = data.get("bins") or {}
    b = bins.get(name)
    if not isinstance(b, dict):
        return None
    hf = b.get("HF_residual")
    n = b.get("n")
    if not isinstance(hf, list) or len(hf) < 2:
        return None
    try:
        p50 = float(hf[1])
    except (TypeError, ValueError):
        return None
    if not isinstance(n, int) or n <= 0:
        return None
    return {
        "p10": float(hf[0]),
        "p50": p50,
        "p90": float(hf[2]) if len(hf) > 2 else None,
        "n": n,
    }


def attach_motion(
    cells: list[Cell],
    motion: dict[str, Any] | None,
    clip_map: dict[str, str],
    min_intervals: int = 10,
) -> None:
    if motion is None:
        return
    for cell in cells:
        clip = clip_map.get(cell.cell_id)
        if clip is None:
            # Accept the C01.webm naming convention as a fallback.
            candidates = [
                key
                for key in motion
                if Path(key).stem.lower() == cell.cell_id.lower()
            ]
            if len(candidates) == 1:
                clip = candidates[0]
            elif len(candidates) > 1:
                cell.motion_error = (
                    f"ambiguous clips for {cell.cell_id}: "
                    + ", ".join(sorted(candidates))
                )
                continue
        if not clip:
            cell.motion_error = (
                f"no clip mapped for {cell.cell_id} "
                "(use --clip-map or C01.webm naming)"
            )
            continue
        key = Path(clip).name
        data = motion.get(key)
        if data is None:
            cell.motion_error = (
                f"clip {key} for {cell.cell_id} is not in the motion JSON"
            )
            continue
        bins = {}
        for bin_name in ("12-25", "25-60"):
            b = _motion_bin(data, bin_name)
            if b is None:
                cell.motion_error = (
                    f"clip {key} for {cell.cell_id} has no usable "
                    f"{bin_name} bin"
                )
                break
            if b["n"] < min_intervals:
                cell.motion_error = (
                    f"clip {key} for {cell.cell_id}: {bin_name} has only "
                    f"{b['n']} intervals (min {min_intervals})"
                )
                break
            bins[bin_name] = b
        else:
            cell.motion = {"clip": key, "bins": bins}


def load_cadence_reference(path: Path) -> dict[str, Any] | None:
    """Read the six-clip FPS/residual relation used in the published study.

    `path` may be the repository root or the summary CSV itself.
    """

    if path.is_file() and path.suffix.lower() == ".csv":
        summary = path
    else:
        summary = path / "telemetry" / "summary.csv"
    if not summary.is_file():
        return None
    xs: list[float] = []
    ys: list[float] = []
    try:
        with summary.open("r", encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh):
                x = float(row["median_real_fps"])
                y = float(row["moderate_residual"])
                xs.append(x)
                ys.append(y)
    except (KeyError, ValueError, OSError):
        return None
    if len(xs) < 3:
        return None
    mx = statistics.fmean(xs)
    my = statistics.fmean(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    if sxx == 0 or syy == 0:
        return None
    slope = sxy / sxx
    r = sxy / math.sqrt(sxx * syy)
    return {
        "slope": slope,
        "r": r,
        "ref_fps": 40.0,
        "source": str(summary),
        "points": len(xs),
    }


def run_analyze_motion(
    videos_dir: Path,
    out_json: Path,
    analyze_script: Path,
) -> dict[str, Any]:
    """Run analyze_motion.py in a temporary videos/ folder.

    analyze_motion.py globs `videos/*.webm` and writes timeline JPEGs next to
    the clips. Symlinking into a temp folder keeps the capture folder clean.
    """

    clips = sorted(videos_dir.glob("*.webm"))
    if not clips:
        raise FileNotFoundError(
            f"no .webm clips in {videos_dir}; analyze_motion.py reads .webm only"
        )
    print(
        f"analyze_motion.py: {len(clips)} clip(s) in {videos_dir}",
        file=sys.stderr,
    )
    with tempfile.TemporaryDirectory(prefix="session-motion-") as tmp:
        tmp_path = Path(tmp)
        video_dir = tmp_path / "videos"
        video_dir.mkdir()
        for clip in clips:
            (video_dir / clip.name).symlink_to(clip.resolve())
        cmd = [
            sys.executable,
            str(analyze_script),
            "--videos",
            str(video_dir),
            "--out",
            str(out_json),
        ]
        proc = subprocess.run(
            cmd, capture_output=True, text=True, check=False
        )
        if proc.returncode != 0:
            raise RuntimeError(
                "analyze_motion.py failed: "
                + (proc.stderr.strip() or proc.stdout.strip() or "unknown error")
            )
    return load_motion_json(out_json)


# ---------------------------------------------------------------------------
# Status and report
# ---------------------------------------------------------------------------


def _cell_reason(cell: Cell, include_motion: bool = False) -> str:
    parts = []
    if cell.errors:
        parts.append("; ".join(cell.errors))
    if cell.warnings:
        parts.append("; ".join(cell.warnings))
    if cell.unpaired_reason:
        parts.append(cell.unpaired_reason)
    if include_motion and cell.motion_error:
        parts.append(cell.motion_error)
    return "; ".join(parts)


def _jitter_cell_ids(comparisons: list[Comparison]) -> set[str]:
    ids: set[str] = set()
    for comp in comparisons:
        if comp.variable == "jitter_label":
            ids.update(c.cell_id for c in comp.cells_a + comp.cells_b)
    return ids


def _cell_display_status(cell: Cell, jitter_ids: set[str]) -> str:
    if cell.status == "invalid":
        return "invalid"
    if cell.unpaired_reason:
        return "unpaired"
    if cell.cell_id in jitter_ids and cell.motion_error:
        return "non-conclusive"
    return cell.status


def _motion_n_label(comp: Comparison, bin_name: str) -> str:
    def values(cells: list[Cell]) -> str:
        ns = [
            str(c.motion["bins"][bin_name]["n"])
            for c in cells
            if c.motion
            and c.motion.get("bins", {}).get(bin_name, {}).get("n")
            is not None
        ]
        return "/".join(ns) if ns else "n/a"

    return f"A {values(comp.cells_a)}; B {values(comp.cells_b)}"


def finalize_comparisons(
    comparisons: list[Comparison],
    cadence: dict[str, Any] | None,
    max_fps_delta: float | None,
) -> None:
    for comp in comparisons:
        comp.cadence = cadence
        reasons = list(comp.reasons)

        for cell in comp.cells_a + comp.cells_b:
            if cell.status != "ok":
                reasons.append(f"{cell.cell_id} invalid: " + "; ".join(cell.errors))
            if comp.variable == "jitter_label" and cell.motion is None:
                if cell.motion_error:
                    reasons.append(f"{cell.cell_id}: {cell.motion_error}")
                else:
                    reasons.append(f"{cell.cell_id}: no motion data")

        if comp.variable == "jitter_label":
            labels = {c.jitter_label for c in comp.cells_a + comp.cells_b}
            if "BOTH FLIPPED" not in labels:
                reasons.append("no BOTH FLIPPED baseline in the pair")
            ubo_a = {c.jitter_ubo for c in comp.cells_a}
            ubo_b = {c.jitter_ubo for c in comp.cells_b}
            if ubo_a and ubo_b and ubo_a == ubo_b:
                reasons.append(
                    "jitter UBO values do not change between cells"
                )
            threshold = 1.0 if max_fps_delta is None else max_fps_delta
            if (
                comp.delta_fps is not None
                and abs(comp.delta_fps) > threshold
            ):
                reasons.append(
                    f"cadence delta {comp.delta_fps:+.2f} FPS exceeds "
                    f"{threshold:.2f} FPS (r = "
                    f"{cadence.get('r', float('nan')):.3f})"
                    if cadence
                    else f"cadence delta {comp.delta_fps:+.2f} FPS exceeds "
                    f"{threshold:.2f} FPS"
                )
        elif comp.variable == "taa_state":
            threshold = 2.0 if max_fps_delta is None else max_fps_delta
            if (
                comp.delta_fps is not None
                and comp.delta_fps < -threshold
            ):
                reasons.append(
                    f"FPS drop {comp.delta_fps:+.2f} exceeds "
                    f"{threshold:.2f} FPS"
                )

        # Cost is required for a conclusive SKIP comparison.
        if comp.chain_a is None or comp.chain_b is None:
            reasons.append("chain GPU cost missing in A or B")
        if comp.taa_a is None or comp.taa_b is None:
            reasons.append("chain TAA cost missing in A or B")

        if comp.variable == "jitter_label":
            if comp.resid_12_25_a is None or comp.resid_12_25_b is None:
                reasons.append("12-25 residual missing in A or B")
            if comp.resid_25_60_a is None or comp.resid_25_60_b is None:
                reasons.append("25-60 residual missing in A or B")

        if not comp.pairs:
            reasons.append("no valid ABBA pair")

        comp.reasons = list(dict.fromkeys(reasons))
        hard = [
            r
            for r in comp.reasons
            if "invalid" in r.lower()
            or "double variable" in r.lower()
            or "no variable" in r.lower()
            or "no valid ABBA pair" in r.lower()
            or "ubo values do not change" in r.lower()
            or "mode changed" in r.lower()
        ]
        if hard:
            comp.status = "invalid"
        elif comp.reasons:
            comp.status = "non-conclusive"
        else:
            comp.status = "ok"


# ---------------------------------------------------------------------------
# CSV and Markdown
# ---------------------------------------------------------------------------


def _fmt(value: Any, digits: int = 2, signed: bool = False) -> str:
    if value is None:
        return "n/a"
    if isinstance(value, float):
        return f"{value:+.{digits}f}" if signed else f"{value:.{digits}f}"
    return str(value)


def _fmt_sd(value: float | None, digits: int = 2) -> str:
    return "n/a" if value is None else f"±{value:.{digits}f}"


def _escape(value: Any) -> str:
    return str(value).replace("|", "\\|")


def _md_table(headers: list[str], rows: list[list[Any]]) -> str:
    lines = [
        "| " + " | ".join(_escape(h) for h in headers) + " |",
        "|" + "|".join("---" for _ in headers) + "|",
    ]
    for row in rows:
        lines.append(
            "| " + " | ".join(_escape(v) for v in row) + " |"
        )
    return "\n".join(lines)


CSV_FIELDS = [
    "row_type",
    "comparison_id",
    "pair_id",
    "cell_id",
    "mode",
    "variable",
    "a_value",
    "b_value",
    "taa_state",
    "jitter_label",
    "pacing_mode",
    "windows",
    "blocks",
    "pairs",
    "fps_a",
    "fps_b",
    "delta_fps",
    "fps_sd",
    "chain_gpu_ms_a",
    "chain_gpu_ms_b",
    "delta_chain_gpu_ms",
    "chain_sd",
    "taa_ms_a",
    "taa_ms_b",
    "delta_taa_ms",
    "taa_sd",
    "taa_total_ms",
    "resid_12_25_a",
    "resid_12_25_b",
    "delta_resid_12_25_pct",
    "resid_12_25_sd",
    "resid_25_60_a",
    "resid_25_60_b",
    "delta_resid_25_60_pct",
    "resid_25_60_sd",
    "cadence_delta_fps",
    "cadence_adj_delta_12_25_pct",
    "cadence_adj_delta_25_60_pct",
    "skipped_frames",
    "skipped_packets",
    "still_ran_frames",
    "still_ran_pct",
    "history_resets",
    "jitter_ubo_x",
    "jitter_ubo_y",
    "status",
    "reason",
]


def write_csv(
    path: Path,
    cells: list[Cell],
    comparisons: list[Comparison],
) -> None:
    rows: list[dict[str, Any]] = []
    jitter_ids = _jitter_cell_ids(comparisons)

    for cell in cells:
        jx, jy = cell.jitter_ubo
        cell_status = _cell_display_status(cell, jitter_ids)
        rows.append(
            {
                "row_type": "cell",
                "cell_id": cell.cell_id,
                "mode": cell.mode_label,
                "taa_state": cell.taa_state,
                "jitter_label": cell.jitter_label,
                "pacing_mode": cell.pacing_mode,
                "windows": cell.n_windows,
                "fps_a": _round(cell.fps),
                "fps_sd": _round(cell.fps_sd),
                "chain_gpu_ms_a": _round(cell.chain_gpu_ms),
                "chain_sd": _round(cell.chain_gpu_sd),
                "taa_ms_a": _round(cell.taa_ms),
                "taa_sd": _round(cell.taa_sd),
                "taa_total_ms": _round(cell.taa_total_ms),
                "skipped_frames": cell.skipped_frames,
                "skipped_packets": cell.skipped_packets,
                "still_ran_frames": cell.still_ran_frames,
                "still_ran_pct": _round(cell.still_ran_pct, 1),
                "history_resets": cell.history_resets,
                "jitter_ubo_x": jx,
                "jitter_ubo_y": jy,
                "status": cell_status,
                "reason": _cell_reason(
                    cell, include_motion=cell.cell_id in jitter_ids
                ),
            }
        )

    for comp in comparisons:
        rows.append(
            {
                "row_type": "comparison",
                "comparison_id": comp.comparison_id,
                "mode": comp.mode_label,
                "variable": comp.variable,
                "a_value": comp.a_value,
                "b_value": comp.b_value,
                "windows": comp.n_windows_a + comp.n_windows_b,
                "blocks": comp.n_blocks,
                "pairs": comp.n_valid_pairs,
                "fps_a": _round(comp.fps_a),
                "fps_b": _round(comp.fps_b),
                "delta_fps": _round(comp.delta_fps),
                "fps_sd": _round(comp.fps_sd),
                "chain_gpu_ms_a": _round(comp.chain_a),
                "chain_gpu_ms_b": _round(comp.chain_b),
                "delta_chain_gpu_ms": _round(comp.delta_chain_ms),
                "chain_sd": _round(comp.chain_sd),
                "taa_ms_a": _round(comp.taa_a),
                "taa_ms_b": _round(comp.taa_b),
                "delta_taa_ms": _round(comp.delta_taa_ms),
                "taa_sd": _round(comp.taa_sd),
                "resid_12_25_a": _round(comp.resid_12_25_a),
                "resid_12_25_b": _round(comp.resid_12_25_b),
                "delta_resid_12_25_pct": _round(
                    comp.delta_resid_12_25_pct, 1
                ),
                "resid_12_25_sd": _round(comp.resid_12_25_sd, 1),
                "resid_25_60_a": _round(comp.resid_25_60_a),
                "resid_25_60_b": _round(comp.resid_25_60_b),
                "delta_resid_25_60_pct": _round(
                    comp.delta_resid_25_60_pct, 1
                ),
                "resid_25_60_sd": _round(comp.resid_25_60_sd, 1),
                "cadence_delta_fps": _round(comp.cadence_delta_fps),
                "cadence_adj_delta_12_25_pct": _round(
                    comp.cadence_adjusted_delta_12_25_pct, 1
                ),
                "cadence_adj_delta_25_60_pct": _round(
                    comp.cadence_adjusted_delta_25_60_pct, 1
                ),
                "status": comp.status,
                "reason": "; ".join(comp.reasons),
            }
        )

        for pair in comp.pairs:
            rows.append(
                {
                    "row_type": "pair",
                    "comparison_id": comp.comparison_id,
                    "pair_id": pair.pair_id,
                    "cell_id": f"{pair.a_cell.cell_id}->{pair.b_cell.cell_id}",
                    "mode": comp.mode_label,
                    "variable": comp.variable,
                    "a_value": comp.a_value,
                    "b_value": comp.b_value,
                    "delta_fps": _round(pair.delta_fps),
                    "delta_chain_gpu_ms": _round(pair.delta_chain_ms),
                    "delta_taa_ms": _round(pair.delta_taa_ms),
                    "delta_resid_12_25_pct": _round(
                        pair.delta_resid_12_25_pct, 1
                    ),
                    "delta_resid_25_60_pct": _round(
                        pair.delta_resid_25_60_pct, 1
                    ),
                    "status": "invalid" if pair.errors else "ok",
                    "reason": "; ".join(pair.errors),
                }
            )

    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "") for key in CSV_FIELDS})


def write_markdown(
    path: Path,
    cells: list[Cell],
    comparisons: list[Comparison],
    cadence: dict[str, Any] | None,
    inputs: dict[str, str],
) -> None:
    lines: list[str] = []
    lines.append("# Session analysis: SKIP TAA and jitter A/B")
    lines.append("")
    lines.append(
        "Generated: "
        + datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    )
    lines.append("")
    lines.append(f"- Log: `{inputs.get('log', 'n/a')}`")
    lines.append(f"- Motion input: `{inputs.get('motion', 'none')}`")
    if cadence:
        lines.append(
            "- Cadence reference: "
            f"r = {cadence['r']:.3f}, slope = {cadence['slope']:.5f} "
            f"residual per FPS, reference {cadence['ref_fps']:.1f} FPS "
            f"({cadence.get('source', 'n/a')})"
        )
    else:
        lines.append(
            "- Cadence reference: not available; raw FPS deltas only."
        )
    lines.append("")
    lines.append(
        "All log values are [Measured]. Cadence-adjusted residuals are "
        "[Estimate]. Deltas are B - A."
    )
    lines.append("")

    lines.append("## Cells")
    lines.append("")
    cell_rows = []
    jitter_ids = _jitter_cell_ids(comparisons)
    for cell in cells:
        cell_status = _cell_display_status(cell, jitter_ids)
        cell_rows.append(
            [
                cell.cell_id,
                cell.mode_label,
                cell.taa_state or "?",
                cell.jitter_label or "?",
                cell.n_windows,
                _fmt(cell.fps),
                _fmt(cell.chain_gpu_ms),
                _fmt(cell.taa_ms),
                _fmt(cell.taa_total_ms),
                f"{cell.skipped_frames} / {cell.skipped_packets}",
                f"{cell.still_ran_frames} ({_fmt(cell.still_ran_pct, 1)}%)",
                cell_status,
            ]
        )
    lines.append(
        _md_table(
            [
                "Cell",
                "Mode",
                "TAA",
                "Jitter",
                "Windows",
                "Real FPS",
                "Chain GPU ms",
                "TAA ms",
                "Total ms",
                "Skipped frames / packets",
                "Still ran",
                "Status",
            ],
            cell_rows,
        )
    )
    lines.append("")

    lines.append("## ABBA comparisons")
    lines.append("")
    if comparisons:
        comp_rows = []
        for comp in comparisons:
            comp_rows.append(
                [
                    comp.comparison_id,
                    comp.mode_label,
                    comp.variable,
                    f"{comp.a_value} -> {comp.b_value}",
                    f"{comp.n_blocks} / {comp.n_valid_pairs}",
                    f"{_fmt(comp.delta_fps, 2, True)} {_fmt_sd(comp.fps_sd)}",
                    f"{_fmt(comp.delta_chain_ms, 2, True)} "
                    f"{_fmt_sd(comp.chain_sd)}",
                    f"{_fmt(comp.delta_taa_ms, 2, True)} "
                    f"{_fmt_sd(comp.taa_sd)}",
                    _fmt(comp.delta_resid_12_25_pct, 1, True),
                    _fmt(comp.delta_resid_25_60_pct, 1, True),
                    comp.status,
                ]
            )
        lines.append(
            _md_table(
                [
                    "#",
                    "Mode",
                    "Variable",
                    "A -> B",
                    "Blocks / pairs",
                    "Δ FPS",
                    "Δ chain ms",
                    "Δ TAA ms",
                    "Δ residual 12-25 %",
                    "Δ residual 25-60 %",
                    "Status",
                ],
                comp_rows,
            )
        )
    else:
        lines.append(
            "No complete A B B A block was found. Check the cell order and "
            "the log lines listed below."
        )
    lines.append("")

    jitter_comps = [
        c for c in comparisons if c.variable == "jitter_label"
    ]
    if jitter_comps:
        lines.append("## Motion residuals (jitter cells)")
        lines.append("")
        motion_rows = []
        for comp in jitter_comps:
            motion_rows.append(
                [
                    comp.comparison_id,
                    _fmt(comp.resid_12_25_a),
                    _fmt(comp.resid_12_25_b),
                    _fmt(comp.delta_resid_12_25_pct, 1, True),
                    _fmt(comp.resid_25_60_a),
                    _fmt(comp.resid_25_60_b),
                    _fmt(comp.delta_resid_25_60_pct, 1, True),
                    _motion_n_label(comp, "12-25"),
                    _motion_n_label(comp, "25-60"),
                    _fmt(comp.cadence_delta_fps, 2, True),
                    _fmt(comp.cadence_adjusted_delta_12_25_pct, 1, True),
                    _fmt(comp.cadence_adjusted_delta_25_60_pct, 1, True),
                    comp.status,
                ]
            )
        lines.append(
            _md_table(
                [
                    "#",
                    "A 12-25",
                    "B 12-25",
                    "Δ 12-25 %",
                    "A 25-60",
                    "B 25-60",
                    "Δ 25-60 %",
                    "n 12-25",
                    "n 25-60",
                    "Δ FPS",
                    "Adj Δ 12-25 %",
                    "Adj Δ 25-60 %",
                    "Status",
                ],
                motion_rows,
            )
        )
        lines.append("")

    bad_rows = []
    jitter_ids = _jitter_cell_ids(comparisons)
    for cell in cells:
        cell_motion_bad = (
            cell.cell_id in jitter_ids and cell.motion_error is not None
        )
        if (
            cell.status != "ok"
            or cell.unpaired_reason
            or cell_motion_bad
            or cell.warnings
        ):
            bad_rows.append(
                [
                    cell.cell_id,
                    _cell_display_status(cell, jitter_ids),
                    _cell_reason(
                        cell, include_motion=cell.cell_id in jitter_ids
                    )
                    or "no reason recorded",
                ]
            )
    for comp in comparisons:
        if comp.status != "ok":
            bad_rows.append(
                [
                    comp.comparison_id,
                    comp.status,
                    "; ".join(comp.reasons) or "no reason recorded",
                ]
            )
    lines.append("## Non-conclusive and invalid rows")
    lines.append("")
    if bad_rows:
        lines.append(
            _md_table(["Row", "Status", "Reason"], bad_rows)
        )
    else:
        lines.append("None.")
    lines.append("")

    lines.append("## Method")
    lines.append("")
    lines.append(
        "- A cell is a run of equal 15 s windows. The log has no cell "
        "delimiter, so ABBA blocks are found at window level: k windows of "
        "A, k of B, k of B, k of A, trying the largest k first (30 s cells "
        "= 2 windows; 20 s cells = 1 window). Leftover windows are marked "
        "unpaired."
    )
    lines.append(
        "- An ABBA block is four consecutive cells with pattern A B B A. "
        "Repeated blocks with the same mode and variable are merged; the "
        "delta is the mean of the adjacent pair deltas and the dispersion is "
        "their sample SD."
    )
    lines.append(
        "- For TAA, A = RUN and B = SKIP. For jitter, A = BOTH FLIPPED and "
        "B = the other setting. A pair is invalid if more than one variable "
        "changes, a required line is missing, or a SKIP cell has no skipped "
        "frames."
    )
    lines.append(
        "- A jitter comparison is conclusive only if |Δ FPS| is at most 1.0 "
        "and both motion bins are present. The published six-clip relation "
        "(r = -0.886) is used only for the cadence-adjusted estimate."
    )
    lines.append(
        "- Motion: `tools/analyze_motion.py`, bins 12-25 and 25-60 px per "
        "four-frame interval; `n` is the number of intervals."
    )
    lines.append(
        "- The script reads a log and optional clips. It does not touch a "
        "console, write to `/data`, or publish anything."
    )
    lines.append("")

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------


def analyze_text(
    text: str,
    motion: dict[str, Any] | None = None,
    clip_map: dict[str, str] | None = None,
    cadence: dict[str, Any] | None = None,
    max_fps_delta: float | None = None,
    min_intervals: int = 10,
    max_cell_windows: int = 4,
) -> tuple[list[Window], list[Cell], list[Comparison]]:
    windows = parse_log(text)
    cells = build_cells(windows, max_cell_windows=max_cell_windows)
    attach_motion(cells, motion, clip_map or {}, min_intervals)
    comparisons = find_comparisons(cells)
    finalize_comparisons(
        comparisons, cadence, max_fps_delta
    )
    return windows, cells, comparisons


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Analyze one SKIP TAA / jitter A/B session log and write CSV + "
            "Markdown. No console access."
        )
    )
    parser.add_argument("--log", required=True, help="payload log to read")
    parser.add_argument(
        "--out-dir",
        default="session-analysis",
        help="folder for session-analysis.csv and .md",
    )
    parser.add_argument(
        "--videos",
        help="folder with the jitter .webm clips (runs analyze_motion.py)",
    )
    parser.add_argument(
        "--motion-json",
        help="precomputed analyze_motion.py JSON; skips --videos",
    )
    parser.add_argument(
        "--clip-map",
        help="CSV mapping cell_id,clip (e.g. C01,jitter-both-a.webm)",
    )
    parser.add_argument(
        "--max-fps-delta",
        type=float,
        default=None,
        help="override the cadence threshold (default: 1.0 jitter, 2.0 TAA)",
    )
    parser.add_argument(
        "--min-intervals",
        type=int,
        default=10,
        help="minimum intervals per motion bin (default: 10)",
    )
    parser.add_argument(
        "--max-cell-windows",
        type=int,
        default=4,
        help="largest cell size to try, in 15 s windows (default: 4)",
    )
    parser.add_argument(
        "--cadence-summary",
        default=None,
        help="telemetry summary.csv for the r=-0.886 reference",
    )
    args = parser.parse_args(argv)

    if args.max_cell_windows < 1:
        print("error: --max-cell-windows must be at least 1", file=sys.stderr)
        return 2
    if args.min_intervals < 0:
        print("error: --min-intervals cannot be negative", file=sys.stderr)
        return 2
    if args.max_fps_delta is not None and args.max_fps_delta < 0:
        print("error: --max-fps-delta cannot be negative", file=sys.stderr)
        return 2

    log_path = Path(args.log).expanduser().resolve()
    if not log_path.is_file():
        print(f"error: log not found: {log_path}", file=sys.stderr)
        return 2
    text = log_path.read_text(encoding="utf-8", errors="replace")

    out_dir = Path(args.out_dir).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    clip_map: dict[str, str] = {}
    if args.clip_map:
        try:
            clip_map = load_clip_map(Path(args.clip_map).expanduser())
        except (OSError, ValueError) as exc:
            print(f"error: clip map: {exc}", file=sys.stderr)
            return 2

    motion: dict[str, Any] | None = None
    motion_source = "none"
    if args.motion_json:
        motion_path = Path(args.motion_json).expanduser().resolve()
        if not motion_path.is_file():
            print(f"error: motion JSON not found: {motion_path}", file=sys.stderr)
            return 2
        try:
            motion = load_motion_json(motion_path)
        except (OSError, ValueError) as exc:
            print(f"error: motion JSON: {exc}", file=sys.stderr)
            return 2
        motion_source = str(motion_path)
    elif args.videos:
        videos_dir = Path(args.videos).expanduser().resolve()
        if not videos_dir.is_dir():
            print(f"error: videos folder not found: {videos_dir}", file=sys.stderr)
            return 2
        analyze_script = Path(__file__).resolve().parent / "analyze_motion.py"
        motion_json = out_dir / "motion-metrics.json"
        try:
            motion = run_analyze_motion(
                videos_dir, motion_json, analyze_script
            )
        except (OSError, RuntimeError, ValueError) as exc:
            print(f"error: motion analysis: {exc}", file=sys.stderr)
            return 2
        motion_source = str(motion_json)

    cadence = None
    if args.cadence_summary:
        summary_path = Path(args.cadence_summary).expanduser().resolve()
        cadence = load_cadence_reference(summary_path)
    else:
        cadence = load_cadence_reference(Path(__file__).resolve().parent.parent)

    windows, cells, comparisons = analyze_text(
        text,
        motion=motion,
        clip_map=clip_map,
        cadence=cadence,
        max_fps_delta=args.max_fps_delta,
        min_intervals=args.min_intervals,
        max_cell_windows=args.max_cell_windows,
    )
    if not windows:
        print(
            "error: no '15 s: chain ... render ... output ...' windows "
            f"found in {log_path}",
            file=sys.stderr,
        )
        return 2

    csv_path = out_dir / "session-analysis.csv"
    md_path = out_dir / "session-analysis.md"
    write_csv(csv_path, cells, comparisons)
    write_markdown(
        md_path,
        cells,
        comparisons,
        cadence,
        {"log": str(log_path), "motion": motion_source},
    )

    ok = sum(1 for c in comparisons if c.status == "ok")
    non = sum(1 for c in comparisons if c.status == "non-conclusive")
    inv = sum(1 for c in comparisons if c.status == "invalid")
    print(
        f"{len(windows)} windows, {len(cells)} cells, "
        f"{len(comparisons)} comparisons: {ok} ok, {non} non-conclusive, "
        f"{inv} invalid"
    )
    print(f"wrote {csv_path}")
    print(f"wrote {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
