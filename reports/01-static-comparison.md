# Report 01 - Static comparison: SOLIZ and full FSR4 against TAA

**Date:** 10 December 2026
**Material:** four urban screenshots (3840x2160 JPEG) and three exploratory forest screenshots
**Status:** corrected edition. Every claim carries **Measured**, **Estimate** or **Hypothesis**.

---

## 1. What we compared

Four screenshots taken over 82 seconds at 11:37-11:38, same location, near-identical camera (SIFT/RANSAC translation under 0.084 px, scale 1.0000, rotation under 0.002 degrees). Modes were declared by the tester; they are not readable from the image itself.

| ID | Declared mode | Time | JPEG bytes |
|---|---|---|---|
| A | SOLIZ 4K | 11:37:28 | 891,611 |
| B | TAA 4K | 11:37:55 | 810,779 |
| C | SOLIZ 1440p | 11:38:25 | 789,609 |
| D | TAA 1440p | 11:38:50 | 782,598 |

Two important framing facts from the payload log and the output chain (**Measured**):

- **TAA was running under FSR4 in all captures.** `TAA RUN` in 667 of 667 logged windows, 0 skipped dispatches. This compares TAA+FSR4 against TAA; it does not isolate FSR4 as a TAA replacement.
- **The 1440p pair carries the system scaler.** "Output 1440P" means a 1440p output that the system scaled 1.5x to 4K when saving the JPEG. The 4K/1440p rows therefore mix two effects.

Build under test: F4x `3e20749`, SHA-256 `9b7d32b3...`, 40,472,240 bytes, pre-guard. Sharpness and Color OFF, RCAS 0, so the measured difference is not a sharpening filter (**Measured**, settings and metric sensitivity check).

---

## 2. The metric, stated plainly

`HF = SD(Y - G0.7(Y)) / SD(Y - G2(Y))`, where `G` is a Gaussian blur with the given sigma in pixels and `Y` is luma.

It is a **normalized high-frequency energy ratio**. It goes up when an image contains more local variation relative to its mid-frequency content. That can be detail, but it can equally be noise, aliasing or stronger local contrast. It is **not** a perceptual quality score and **not** an accuracy score.

Why we still use it: it is cheap, deterministic and comparable across images of the same scene. Why we do not lead with it: in this dataset it points the opposite way to edge width, which is the thing a reader actually perceives as sharpness.

---

## 3. Results

### 3.1 Aggregate, within pairs only

| Comparison | HF ratio | Laplacian SD | Regions agreeing |
|---|---|---|---|
| SOLIZ / TAA at 4K (A/B) | **+15.50%** (CI [12.59, 21.28]) | +42.97% | 16/16 |
| SOLIZ / TAA at 1440p (C/D) | **+3.73%** (CI [2.46, 4.80]) | - | 16/16 |
| SOLIZ 4K / SOLIZ 1440p (A/C) | +15.79% | - | 16/16 |
| TAA 4K / TAA 1440p (B/D) | +2.83% | - | 13/16 |

Read the last two rows carefully: they are **Measured**, but they compare different output paths and include the system 1.5x scaler. They are not a clean resolution experiment.

Confidence intervals are bootstrap intervals within a single image pair. They say how stable the median is across regions of that pair. They do **not** say the effect would repeat in another scene, another session or another build.

### 3.2 Per region

| Region | SOLIZ 4K | TAA 4K | Change | SOLIZ 1440p | TAA 1440p | Change |
|---|---|---|---|---|---|---|
| ALPHA sign | 0.3134 | 0.2519 | +24.4% | 0.2760 | 0.2597 | +6.3% |
| palm trunk | 0.3207 | 0.2773 | +15.6% | 0.2795 | 0.2677 | +4.4% |
| palm fronds | 0.3681 | 0.3423 | +7.6% | 0.2922 | 0.2818 | +3.7% |
| distant canopy | 0.3890 | 0.3372 | +15.4% | 0.2860 | 0.2822 | +1.4% |
| right trees | 0.3608 | 0.3101 | +16.4% | 0.2953 | 0.2841 | +4.0% |
| fence | 0.3948 | 0.3157 | +25.0% | 0.3123 | 0.2921 | +6.9% |
| red awnings | 0.3614 | 0.3034 | +19.1% | 0.3093 | 0.2981 | +3.8% |
| wall corner | 0.2630 | 0.2374 | +10.8% | 0.2326 | 0.2306 | +0.9% |
| SUV wheel | 0.3044 | 0.2774 | +9.7% | 0.2774 | 0.2725 | +1.8% |
| silver SUV side | 0.3391 | 0.2752 | +23.2% | 0.2849 | 0.2781 | +2.5% |
| distant car | 0.3577 | 0.2915 | +22.7% | 0.3031 | 0.2838 | +6.8% |
| yellow text | 0.2946 | 0.2606 | +13.0% | 0.2880 | 0.2726 | +5.6% |
| curb | 0.3126 | 0.2777 | +12.6% | 0.2735 | 0.2637 | +3.7% |
| asphalt foreground | 0.3329 | 0.2952 | +12.8% | 0.2934 | 0.2851 | +2.9% |
| asphalt mid | 0.3401 | 0.3123 | +8.9% | 0.3137 | 0.3083 | +1.8% |
| charging posts | 0.3468 | 0.2859 | +21.3% | 0.2916 | 0.2798 | +4.2% |

Vegetation and hard geometry diverge in a suggestive way: the largest ratios (fence +25.0%, ALPHA sign +24.4%, silver SUV side +23.2%) are not all foliage, so "vegetation noise" alone does not explain the pattern. It also does not prove detail. That is what a controlled edge measurement would settle, and this dataset does not have one that is reproducible.

### 3.3 Subsets

- Nine predominantly static geometry/texture regions: +13.05% at 4K, +3.76% at 1440p.
- Four vegetation regions: +15.50% at 4K, +3.82% at 1440p.

Both are medians of paired ratios within one image pair.

---

## 4. The edge-width table in v1 is withdrawn

The previous edition printed 10-90% edge transition widths for "236 matched edge locations, 944 profiles". No generator script and no raw measurements exist for it, so it cannot be reproduced. It is withdrawn here rather than republished.

What its own numbers showed, for the record: the 4K SOLIZ widths are 0.01 to 0.41 px narrower than TAA at 4K, but the 4K SOLIZ image is not the narrowest of the four in any of the five elements, and the 1440p SOLIZ column is the narrowest in three of the five. A meaningful detail gain would show up as a consistent narrowing, and it does not.

This is the strongest internal contradiction in the whole study, and it is why the +15.50% is described as energy rather than detail.

---

## 5. Robustness checks

| Check | Result | Status |
|---|---|---|
| JPEG re-encode with original quantization tables | changes the ratio by 0.15 pp or less | Measured |
| Sharpening filters | Sharpness/Color OFF, RCAS 0, no RCAS spectral signature | Measured |
| Alignment between images | translation under 0.084 px, scale 1.0000 | Measured |
| Duplicate-frame noise floor (codec) | median 0.0000, p90 0.036-0.061 | Measured |
| Mode labels | declared by the tester; `VIDEO-MANIFEST.json` says "not yet verified in video" | Not verified |

If any two labels were crossed, the +15.50% becomes about -13.4%. That is the single largest risk in this report, and no amount of statistics removes it. It needs per-capture logging.

---

## 6. What we would need to call this a detail result

1. A reproducible edge-width measurement on the same crops, with its generator committed.
2. A second and third scene, plus a rerun in another session.
3. Per-capture timestamps matched to the payload log, so the mode labels stop being testimony.
4. A 4K TAA control at the same cadence, since the neural 4K clips run slower.

Until then: **the measured difference is real inside this pair, and its interpretation as image quality is not.**
