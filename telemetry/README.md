# Telemetry and machine-readable data

| File | Contents |
|---|---|
| `urban-metrics.json` | 16 regions, four modes, raw values per metric: HF ratio, Laplacian SD, means and spread. This is the source of the static report and of page 4-5 of the PDF. |
| `forest-metrics.json` | Nine regions across three exploratory screenshots, plus the region boxes. |
| `motion-metrics.json` | Per mode, per displacement bin: residual, sample counts, and the other patch statistics. |
| `view-metrics.json` | The per-view checks used in the motion method (tracked tracks, inlier fractions, residuals). |
| `VIDEO-MANIFEST.json` | Clip inventory: source filename, declared mode, output, bytes, SHA-256, transfer status. |
| `summary.csv` | One row per mode: sampled median FPS, min, max, moderate and fast residual with sample counts. |
| `SHA256SUMS.txt` | Hashes of the seven original screenshots and the six clips. |
| `log_summary.json` | Aggregated payload log: per-block chain names, render/output, applies, inserted, resets, GPU min/avg, TAA cost. No device identifiers, no timestamps, no paths. |

## Notes

- All values are as produced on 10 December 2026 and are not post-processed.
- `log_summary.json` is aggregated from the original payload log. The raw log is not published: it contains device-specific paths and process identifiers that are not needed to check any claim here.
- The clips themselves are release assets, not repository files. Their hashes in `VIDEO-MANIFEST.json` and `SHA256SUMS.txt` are the integrity check.
- Numbers in `summary.csv` come from the HUD samples. Continuous-log medians are quoted in the report and come from `log_summary.json`.
