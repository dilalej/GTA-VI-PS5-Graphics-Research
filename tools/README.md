# Tools

Scripts that regenerate the numbers and the report. They are small, dependency-light and written to be read as much as run.

| Script | Purpose | Status |
|---|---|---|
| `build_report.py` | Rebuilds the v1 PDF from the data files present in the capture folder. | Reproduces v1 with identical text and byte size. |
| `build_report_v2.py` | Rebuilds the corrected 11-page PDF, including the corrections page. | Produces the published `reports/FSR4_BASE_PS5_TECHNICAL_REPORT_v2.pdf`. |
| `analyze_motion.py` | Regenerates the motion metrics from the six clips: every fourth frame, tracking, residual bins. | Reproduces `motion-metrics.json`. |
| `analyze_views.py` | Per-view checks used alongside the motion method. | Reproduces `view-metrics.json`. |
| `edge_temporal.py` | Subpixel edge measurement: position, 10-90% width, jitter, double edge. | Validated: 0.010 px position MAE, 0.009 px jitter MAE. |
| `validate_edge_metric.py` | Synthetic test harness for the edge measurement, 300 cases per test. | PASS on position, jitter and 60/40 double edge; FAIL to resolve a 30% ghost at 2 px. |
| `metric_sensitivity.py` | A/B of the static metric against JPEG re-encoding and sharpening. | Reproducible; +15.50% stable, Laplacian SD not conclusive. |
| `spectrum_check.py` | Checks whether the static difference has a sharpening spectral signature. | Reproducible; no RCAS signature. |

## Requirements

```
python3 -m pip install pymupdf numpy opencv-python pillow
```

`build_report.py` and `build_report_v2.py` expect to run from a folder containing the original screenshots and `videos/`, because they read the images directly rather than trusting cached JSON. That is deliberate: if the images change, the numbers must change.

## Reproducibility claim

The strongest claim in this repository is that the v1 report regenerates byte-for-byte (2,815,668 bytes, identical text on all ten pages), the metrics JSON regenerate identically, and all 13 evidence hashes match. The corrections changed the interpretation, not the arithmetic.

## What is not here

No payload binaries, no model weights, no third-party patch code. The tools measure images and logs; they do not modify a console.
