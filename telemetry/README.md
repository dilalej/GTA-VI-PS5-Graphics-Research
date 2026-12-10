# Telemetry and machine-readable data

| File | Contents |
|---|---|
| `urban-metrics.json` | 16 regions, four modes, raw values per metric: HF ratio, Laplacian SD, means and spread. Source of the static report and of pages 4-5 of the PDF. |
| `forest-metrics.json` | Nine regions across three exploratory screenshots, plus the region boxes. |
| `motion-metrics.json` | Per mode, per displacement bin: residual, sample counts and the other patch statistics. 599 KB. |
| `view-metrics.json` | The per-view checks used in the motion method (tracked features, inlier fractions, residuals). |
| `log_summary.json` | Aggregated payload log: per-block chain names, render and output size, applies, inserted, resets, GPU min/avg and TAA cost; 667 pacing and skip records; 410 chain windows with 63 resets. No device identifiers, no timestamps, no paths. |
| `edge/` | Per-clip edge analysis: `*_intervals.csv` and `summary.json` from the subpixel measurement, plus `metric_validation.json` from the synthetic test (position 0.0104 px MAE, jitter 0.0092 px, 30% ghost at 2 px not resolved). 344 KB. |
| `VIDEO-MANIFEST.json` | Clip inventory: source filename, declared mode, output, bytes, SHA-256, transfer status. |
| `summary.csv` | One row per mode: sampled median FPS, min, max, moderate and fast residual with sample counts. |
| `SHA256SUMS.txt` | Hashes of the seven original screenshots and the six clips. |

## Notes

- All values are as produced on 10 December 2026 and are not post-processed.
- `log_summary.json` is aggregated from the original payload log. The raw log is not published: it contains device-specific paths and process identifiers that are not needed to check any claim here.
- The continuous FPS medians quoted in the report come from `log_summary.json`: 38.9 SOLIZ 1440p (n=30), 32.2 SOLIZ 4K (n=20), 36.3 full FSR4 1440p (n=8), 26.8 full FSR4 4K (n=2). TAA 1440p has no continuous median in this set.
- `edge/summary.json` holds the per-clip, per-bin edge statistics behind `reports/02-temporal-stability.md`; the CSV files are the accepted intervals themselves.
- `SHA256SUMS.txt` has two halves: the seven image lines point into `comparisons/screenshots/` and verify in the repository with `shasum -a 256 -c telemetry/SHA256SUMS.txt` from the root; the six `videos/...` lines refer to the release assets and verify once they are downloaded into `capture-data/videos/`.
- Numbers in `summary.csv` come from the HUD samples; the continuous-log medians are a different series and are quoted separately.
