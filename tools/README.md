# Tools

Scripts that regenerate the numbers and the report. They are small, dependency-light and written to be read as much as run. All of them take arguments and fail with a plain message when the captures are missing.

| Script | Purpose | Status |
|---|---|---|
| `build_report.py` | Rebuilds the v1 PDF. Archive reproduction only: it regenerates the superseded report, claims included. | Reproduces v1 with identical text and byte size. |
| `build_report_v2.py` | Rebuilds the corrected 11-page PDF, including the corrections page and the licence notice. | Produces the published `reports/FSR4_BASE_PS5_TECHNICAL_REPORT_v2.pdf`. |
| `analyze_motion.py` | Regenerates the motion metrics from the six clips: every fourth frame, tracking, residual bins. | Reproduces `motion-metrics.json`. |
| `analyze_views.py` | Per-view checks used alongside the motion method. | Reproduces `view-metrics.json`. |
| `edge_temporal.py` | Subpixel edge measurement: position, 10-90% width, jitter, double edge. | Validated: 0.010 px position MAE, 0.009 px jitter MAE. |
| `validate_edge_metric.py` | Synthetic test harness for the edge measurement, 300 cases per test. | PASS on position, jitter and 60/40 double edge; FAIL to resolve a 30% ghost at 2 px. |
| `metric_sensitivity.py` | A/B of the static metric against JPEG re-encoding and sharpening. | Reproducible; +15.50% stable, Laplacian SD not conclusive. |
| `spectrum_check.py` | Checks whether the static difference has a sharpening spectral signature. | Reproducible; no RCAS signature. |

## The `capture-data/` layout

The images and clips are not duplicated in git (the clips are release assets), so the scripts read from a folder you assemble:

```
capture-data/
  Grand Theft Auto VI_20261210111843.jpg   # the seven original captures
  ...                                       # from comparisons/screenshots/*/
  urban-metrics.json                        # copy from telemetry/
  forest-metrics.json
  videos/
    01_TAA_1440p.webm                       # the six clips, from the release
    ...
```

Then:

```bash
python3 tools/build_report_v2.py --data capture-data --out build
python3 tools/analyze_motion.py  --videos capture-data/videos
python3 tools/analyze_views.py   --videos capture-data/videos
python3 tools/metric_sensitivity.py --data capture-data
python3 tools/spectrum_check.py     --data capture-data
```

`--out` for the report scripts is a folder; for the analysis scripts it is a JSON path. Without it, the analysis writes next to the clips.

## Requirements

```
python3 -m pip install pymupdf numpy opencv-python pillow
```

The report builders read the images directly rather than trusting cached JSON. That is deliberate: if the images change, the numbers must change.

## Reproducibility claim

The strongest claim in this repository is that the v1 report regenerates byte-for-byte (2,815,668 bytes, identical text on all ten pages), the metrics JSON regenerate identically, and all 13 evidence hashes match. The corrections changed the interpretation, not the arithmetic.

## What is not here

No payload binaries, no model weights, no third-party patch code. The tools measure images and logs; they do not modify a console.
