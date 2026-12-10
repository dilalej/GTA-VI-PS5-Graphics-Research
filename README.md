# GTA VI on base PS5: FSR4 image-quality research

Single-session, exploratory measurements of AMD FSR4 (as shipped by the `ps5-mvfg-fsr4` project) versus the game's own TAA on a base PlayStation 5 running GTA VI. We publish the raw captures, the metrics, the scripts and the corrections, including the parts that went wrong.

**Status:** v0.1, 10 December 2026. A corrected edition of an earlier report plus the audiovisual evidence. Not an independent replication, and not a bug report.

---

## The short version

We set out to answer "is SOLIZ sharper than TAA at 4K?". The honest answer is that the question was wrong twice.

1. **The FSR4 path never removed TAA.** The payload log shows `TAA RUN` in 667 of 667 logged windows and 0 skipped dispatches. So this is **TAA + FSR4 against TAA**, not FSR4 instead of TAA. SKIP existed in the build and was never exercised.
2. **What grew by 15.5% is high-frequency energy, not detail.** Edge transition widths do not shrink consistently. The measured value is a normalized spectral ratio, and a noise or aliasing increase would raise it too.

What still holds, and is worth someone's time:

| Finding | Value | Confidence |
|---|---|---|
| TAA state during the FSR4 captures | `TAA RUN`, 667/667 windows | **Measured** (payload log) |
| 4K cost of TAA that a SKIP path would save | 3.3 ms per frame | **Measured** (GPU timestamps) |
| SOLIZ 4K FPS with SKIP | ~37-38 instead of 33 | **Estimate** |
| Full FSR4 4K FPS with SKIP | ~32 instead of 29 | **Estimate** |
| Static high-frequency ratio, SOLIZ vs TAA at 4K | +15.50% (CI [12.59, 21.28]), 16/16 ROIs | **Measured**, within one image pair |
| Same ratio at 1440p | +3.73% (CI [2.46, 4.80]) | **Measured**, within one image pair |
| Temporal residual at matched cadence (1440p) | +8.4% SOLIZ, -6.0% full FSR4 | **Measured**, one clip per mode |
| Same residual at 4K (+19.3% / +29.2%) | Confounded with 33/29 vs 40 FPS; r = -0.886 | Exploratory |
| Edge jump during fast pans (4K, 180-720 px/s) | +46-48% versus TAA | **Measured** on downscaled 1080p video |
| Cause of the shimmer | Jitter sign, history resets, no reactive mask | **Hypothesis** |
| SKIP quality (ghosting, alpha, history debt) | Unknown | **Untested** |

**The useful contribution is the SKIP question, not the image comparison.** If you maintain an FSR4 port and your build runs TAA alongside it, 3.3 ms per frame at 4K is sitting on the floor.

---

## What was actually captured

```mermaid
flowchart LR
  A["Game render<br/>1080p internal"] --> B["Game TAA<br/>RUN in 667/667"]
  B --> C["FSR4 dispatches<br/>SOLIZ S3 or full P5h"]
  C --> D["Post and HUD<br/>output 2160p or 1440p"]
  D --> E["PS5 capture<br/>JPEG 3840x2160<br/>WebM 1920x1088"]
  B -.->|"SKIP would remove this"| C
```

- **Output 4K** is a 2160p post chain fed by a 1080p internal render. A 4K JPEG is not proof of native 4K rendering.
- **Output 1440P** is a 1440p output that the system scales 1.5x to 4K when the JPEG is saved, so that pair carries the system scaler.
- **Videos** are 1920x1088 VP9, 10-bit HDR (BT.2020 / PQ), about 59.94 fps. The 4K clips arrive downscaled roughly 2x, the 1440p clips about 1.33x.
- **Build under test:** F4x `3e20749`, SHA-256 `9b7d32b3...`, 40,472,240 bytes, pre-guard, Sharpness and Color OFF, RCAS 0.
- **Framing:** four urban screenshots over 82 seconds with near-identical camera (SIFT/RANSAC translation below 0.084 px, scale 1.0000), three exploratory forest screenshots, and six short manually panned clips (30-37 s each) totalling 11,892 sampled frames.

![The four urban captures: top row SOLIZ 4K and TAA 4K, bottom row SOLIZ 1440p and TAA 1440p](comparisons/screenshots/urban/urban-overview.jpg)

*The four urban captures, A/B on top, C/D below. The camera barely moved; the difference between the images is the mode.*

![Aligned crop montage of foliage, A B C left to right](comparisons/screenshots/forest/triple-right_foliage.jpg)

*Aligned crop montage of the same foliage, exploratory forest set, A/B/C left to right. Actual crops, not mockups. Every crop in the repository is at native pixel coordinates so nothing is resampled before measurement.*

---

## Performance, as sampled

Seven HUD reads per clip, not continuous telemetry. The 40 FPS modes sit on a `40 LOCK` limiter at 39.96, so the number tells you nothing about remaining headroom.

| Mode | Sampled median | Continuous log median | Read it as |
|---|---|---|---|
| TAA 1440p | 40 | - | At the cap; no continuous median in this set |
| SOLIZ 1440p | 40 | 38.9 (n=30) | At the cap in the samples; 38.9 sustained |
| FSR4 1440p | 38 | 36.3 (n=8) | Below the cap |
| SOLIZ 4K | 33 | 32.2 (n=20) | Includes 3.3 ms of redundant TAA |
| FSR4 4K | 29 | 26.8 (n=2) | Includes 3.3 ms of redundant TAA |
| TAA 4K | 40 | - | At the cap, with sampled drops to 37 |

At 4K the frame is GPU-bound, and the measured cost explains the sampled FPS: full FSR4 adds about 4.2 ms over SOLIZ, and the observed drop matches. A 40 FPS frame budget is 25 ms; the 4K neural modes need 30 to 34.5 ms with TAA still running.

![Sampled FPS by mode](charts/fps-sampled.svg)

## Motion stability, and the trap in it

![Temporal residual by mode](charts/residual-cadence.svg)

The 4K rows look alarming until you notice they also run at 33 and 29 FPS. At matched cadence in 1440p the ranking reverses for the full model. Across all six clips the residual tracks frame rate at r = -0.886, which is why we do not present the 4K numbers as an image-quality effect.

---

## What this does not show

- **Not a quality ranking.** No metric here is a perceptual score. More high-frequency energy can be more detail, more noise, or more aliasing.
- **Not statistically replicated.** One image pair per resolution, one clip per mode. 16/16 regions agreeing is spatial consistency, not significance.
- **Not 4K native motion.** The clips cannot resolve 1-2 px edges at 4K.
- **Not a SKIP result.** SKIP was never run. Its cost saving is measured; its image quality is unknown.
- **Not a diagnosis of the shimmer.** The tester saw jagged edges in fast 4K pans. Three candidate causes are named, none proven.
- **Not a claim about the developer's intent.** We do not know whether running TAA under FSR4 is deliberate, a default, or an artefact of this build.

---

## Repository map

| Path | Contents |
|---|---|
| [`reports/FSR4_BASE_PS5_TECHNICAL_REPORT_v2.pdf`](reports/FSR4_BASE_PS5_TECHNICAL_REPORT_v2.pdf) | Corrected 11-page report, with a page listing every change |
| [`reports/archive/`](reports/archive/) | The original v1 PDF, preserved unmodified |
| [`reports/01-static-comparison.md`](reports/01-static-comparison.md) | Urban and forest screenshots, metric definition, limitations |
| [`reports/02-temporal-stability.md`](reports/02-temporal-stability.md) | Subpixel edge analysis in motion, validations, limits |
| [`reports/03-performance-budget.md`](reports/03-performance-budget.md) | Capture pipeline, block costs, frame budget |
| [`charts/`](charts/) | The two README charts, generated from `telemetry/summary.csv` by `charts/generate_charts.py` |
| [`methodology/`](methodology/) | How the captures, metrics and validations work |
| [`telemetry/`](telemetry/) | Machine-readable metrics, video manifest, hashes |
| [`comparisons/screenshots/`](comparisons/screenshots/) | Original crops and aligned montages |
| [`comparisons/videos/`](comparisons/videos/) | Clip index; the six WebM files ship as [release assets](https://github.com/dilalej/GTA-VI-PS5-Graphics-Research/releases/tag/evidence-v1) |
| [`experimental-patches/`](experimental-patches/) | Two diffs, two test protocols and the one-session runbook, with honest validation status |
| [`integration/`](integration/) | Cave map of the eboot padding: who writes where, and which combinations cannot coexist |
| [`tools/`](tools/) | Scripts that regenerate the numbers and the PDF |

Heavy media lives in [releases](https://github.com/dilalej/GTA-VI-PS5-Graphics-Research/releases/tag/evidence-v1), not in the git history: six clips, about 455 MB.

---

## Reproducing

```bash
python3 -m pip install pymupdf numpy opencv-python pillow
mkdir -p capture-data/videos
# 1. the seven JPEG originals
cp comparisons/screenshots/forest/*.jpg comparisons/screenshots/urban/originals/*.jpg capture-data/
# 2. the seven crops used as figures
cp comparisons/screenshots/urban/urban-{overview,ALPHA-sign,fence,distant-canopy,yellow-text}.jpg capture-data/
cp comparisons/screenshots/forest/triple-{right_foliage,distant_tree}.jpg capture-data/
cp comparisons/screenshots/temporal/roof-matched-angle.jpg capture-data/videos/
# 3. telemetry, then the six clips from the release
cp telemetry/*.json capture-data/
for c in 01_TAA_1440p 02_FSR4-SOLIZ_1440p 03_FSR4_1440p 04_FSR4_4K 05_FSR4-SOLIZ_4K 06_TAA_4K; do
  curl -L --output-dir capture-data/videos -O \
    "https://github.com/dilalej/GTA-VI-PS5-Graphics-Research/releases/download/evidence-v1/$c.webm"
done
# 4. build (skips nothing: it stops and lists any missing figure)
python3 tools/build_report_v2.py --data capture-data --out build
```

`capture-data/` is not in the repository: the seven 4K originals and the seven crops live in `comparisons/screenshots/`, the copied JSON in `telemetry/`, and the clips are release assets. `build_report_v2.py` refuses to write a PDF when a figure is missing and names the file, so a 116 KB report with no images cannot happen silently.

The v1 report regenerates from `tools/build_report.py` with identical text and byte size. Of the 13 evidence hashes, the seven images verify from a clean clone; the six clips verify once the release assets are downloaded.

To check the temporal claim yourself, `tools/edge_temporal.py` measures subpixel edge position, 10-90% width, jitter and double edges, and `tools/validate_edge_metric.py` runs 300 synthetic cases per test. It passes position (0.010 px MAE) and jitter (0.009 px); it does not resolve a 30% ghost at 2 px.

---

## Next measurements, in priority order

1. **SKIP TAA against RUN at 4K**, same scene, same route, three 60-second passes. This is the one experiment the study lacks; [`experimental-patches/SESSION-RUNBOOK.md`](experimental-patches/SESSION-RUNBOOK.md) sequences it with the jitter A/B in one hour.
2. **Jitter A/B at 4K**: both axes flipped versus game-supplied, at 180-360 and 360-720 px/s pans.
3. **Per-capture timestamping** of the payload log, so labels stop being testimony.
4. **Equal-cadence replication** with 2-3 clips per mode at 1440p.
5. **Native or higher-bitrate 4K motion capture**, before any aliasing claim.

---

## Licence and attribution

Text, charts and measurements: CC BY 4.0. Scripts: MIT. The patches under `experimental-patches/` are diffs against GPL-3.0-or-later code and are distributed under GPL-3.0-or-later. Game imagery is not licensed by us; see [LICENSING.md](LICENSING.md).

This research studies third-party work and ships no third-party code, binaries, weights or XML. Game imagery is used under the notice in [LICENSING.md](LICENSING.md); [ACKNOWLEDGEMENTS.md](ACKNOWLEDGEMENTS.md) credits every project we build on.

Research and testing by Alejandro, with AI assistance from the "La Banda del Patio" agent team. Measurements, corrections and text were produced by that collaboration; the mistakes are ours too, and the changelog shows them.
