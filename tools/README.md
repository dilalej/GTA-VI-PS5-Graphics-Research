# Tools

Scripts that regenerate the numbers and the report. They are small, dependency-light and written to be read as much as run. All of them take arguments and fail with a plain message when the captures are missing.

| Script | Purpose | Status |
|---|---|---|
| `build_report.py` | Rebuilds the v1 PDF. Archive reproduction only: it regenerates the superseded report, claims included. | Reproduces v1 with identical text and byte size. |
| `build_report_v2.py` | Rebuilds the corrected 11-page PDF, including the corrections page and the licence notice. | Produces the published `reports/FSR4_BASE_PS5_TECHNICAL_REPORT_v2.pdf`. |
| `analyze_motion.py` | Regenerates the motion metrics from the six clips: every fourth frame, tracking, residual bins. | Reproduces `motion-metrics.json`. |
| `analyze_views.py` | Per-view checks used alongside the motion method. | Reproduces `view-metrics.json`. |
| `edge_temporal.py` | Subpixel edge measurement: position, 10-90% width, jitter, double edge. | Validated: 0.010 px position MAE, 0.009 px jitter MAE. |
| `analyze_session.py` | Parses a SKIP TAA / jitter session log, matches ABBA cells, reads motion clips and writes CSV + Markdown. | Tested on synthetic logs; not run on a console session yet. |
| `test_analyze_session.py` | Synthetic log tests: valid ABBA, 2-window cells, missing line, broken order, double variable, mode change, cadence, missing cost, jitter UBO. | PASS (11 tests). |
| `validate_edge_metric.py` | Synthetic test harness for the edge measurement, 300 cases per test. | PASS on position, jitter and 60/40 double edge; FAIL to resolve a 30% ghost at 2 px. |
| `metric_sensitivity.py` | A/B of the static metric against JPEG re-encoding and sharpening. | Reproducible; +15.50% stable, Laplacian SD not conclusive. |
| `spectrum_check.py` | Checks whether the static difference has a sharpening spectral signature. | Reproducible; no RCAS signature. |

## The `capture-data/` layout

The images and clips are not duplicated in git (the clips are release assets), so the scripts read from a folder you assemble:

```
capture-data/
  Grand Theft Auto VI_20261210111843.jpg   # 7 original captures (3 forest + 4 urban)
  Grand Theft Auto VI_20261210111939.jpg
  Grand Theft Auto VI_20261210112811.jpg
  Grand Theft Auto VI_20261210113728.jpg
  Grand Theft Auto VI_20261210113755.jpg
  Grand Theft Auto VI_20261210113825.jpg
  Grand Theft Auto VI_20261210113850.jpg
  urban-overview.jpg                       # 7 crops used as figures
  urban-ALPHA-sign.jpg
  urban-fence.jpg
  urban-distant-canopy.jpg
  urban-yellow-text.jpg
  triple-right_foliage.jpg
  triple-distant_tree.jpg
  urban-metrics.json                       # from telemetry/
  forest-metrics.json
  VIDEO-MANIFEST.json
  videos/
    roof-matched-angle.jpg
    motion-metrics.json                    # written by analyze_motion.py
    01_TAA_1440p.webm                      # the six clips, from the release
    ...
```

Assemble it with the copy commands in the repository README; `build_report_v2.py` stops with the list of missing figures instead of writing a PDF without them.

```bash
python3 tools/build_report_v2.py --data capture-data --out build
python3 tools/analyze_motion.py  --videos capture-data/videos --out capture-data/videos/motion-metrics.json
python3 tools/analyze_views.py   --videos capture-data/videos --out capture-data/videos/view-metrics.json
python3 tools/metric_sensitivity.py --data capture-data
python3 tools/spectrum_check.py     --data capture-data
```

`--out` for the report scripts is a folder; for the analysis scripts it is a JSON path. `build_report_v2.py` also accepts `motion-metrics.json` in the root of `capture-data/`, as shipped in `telemetry/`, so you can skip the two analysis steps when the clips are absent.

## Session analysis

`analyze_session.py` reads one payload log from a SKIP TAA / jitter session and writes `session-analysis.csv` plus `session-analysis.md`. It does not touch a console.

```bash
python3 tools/analyze_session.py --log session.txt --out-dir session-out \
  --videos capture-data/videos --clip-map session-out/clips.csv
```

The clip map is a small CSV:

```
cell_id,clip
C01,jitter-both-a.webm
C02,jitter-game-a.webm
```

Without `--clip-map`, clips named `C01.webm`, `C02.webm`, and so on are used. `--motion-json` reads a precomputed `analyze_motion.py` JSON instead of running it again; `--videos` must contain `.webm` clips because that is what `analyze_motion.py` reads.

The payload log has no explicit cell delimiter. The script therefore finds ABBA blocks at window level: k windows of A, k of B, k of B, k of A, trying 2-window (30 s) cells before 1-window (20 s) cells. `--max-cell-windows` changes the search range. Missing lines, missing clips and broken order are listed with the cell name in the Markdown report.

`analyze_session.py` uses the standard library only. `--videos` needs the same OpenCV/Pillow stack as `analyze_motion.py`; `--motion-json` avoids that step.

Tests:

```bash
python3 tools/test_analyze_session.py -v
```

## Requirements

```
python3 -m pip install pymupdf numpy opencv-python pillow
```

The report builders read the images directly rather than trusting cached JSON. That is deliberate: if the images change, the numbers must change.

## Reproducibility claim

The strongest claim in this repository is that the v1 report regenerates byte-for-byte (2,815,668 bytes, identical text on all ten pages), the metrics JSON regenerate identically, and all 13 evidence hashes match: the seven images verify from a clean clone, the six clips once the release assets are downloaded. The corrections changed the interpretation, not the arithmetic.

## What is not here

No payload binaries, no model weights, no third-party patch code. The tools measure images and logs; they do not modify a console.
