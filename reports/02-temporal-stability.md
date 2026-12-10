# Temporal Stability: Subpixel Edge Jitter in FSR4 and TAA Captures

**Series:** GTA VI on base PS5, graphics research notes 02. **Date:** 10 December 2026. **Status:** corrected edition, published with v0.1.

## Scope

This note asks whether the FSR4 paths are less stable than native TAA during camera motion. Six clips from the same title on a base PS5 cover TAA, FSR4-SOLIZ LITE and FSR 4.1.2 at 1440p and 4K output; all are 1920x1088, so the 4K output is decimated in capture. [Measured]

## Summary

- In fast pans of 180-720 px/s, the median frame-to-frame edge jump in FSR4 4K is 46-48% larger than in TAA 4K. [Measured]
- Absolute edge-position error is highest in FSR4 4K at 360-720 px/s, but the ranking is not uniform. [Measured]
- The material cannot demonstrate a native 4K aliasing defect. [Estimate]
- Higher high-frequency residual does not mean a worse image: it mixes edge motion, width, contrast, cadence and compression. [Estimate]
- Double TAA+FSR4 accumulation is ruled out by code and log. [Measured]
- Jitter sign, history resets and the missing reactive mask remain hypotheses. [Hypothesis]

## Method

A background-only mask excludes the character and HUD, and global motion uses a partial affine model fitted by RANSAC. [Measured] Speeds are background pixels per second at capture resolution. [Measured]

For each frame, up to 120 probes are placed on strong, coherent gradients (coherence above 0.80). [Measured] Each probe samples a profile perpendicular to the edge at 0.25 px spacing over plus or minus 6 px, averaged 5 px along the tangent. [Measured] Subpixel 10-90% crossings give position and width. [Measured] Step edges and thin dark lines (cables) are measured separately. [Measured]

Probes are tracked with the affine prediction. [Measured] The residual is measured position minus prediction; its high-frequency component, after removing a local trend, is edge jitter. [Measured] A double edge is recorded when a second gradient peak reaches at least 35% of the main peak and is at least 1.5 px away. [Measured] Ghosting is probed by shifting the previous profile to see whether it better matches the current one. [Measured]

## Synthetic validation

The code was tested on synthetic profiles with known geometry. [Measured] Position and width used 300 cases each; jitter, 40 frames of a known sinusoid; double edge, one constructed 60/40 profile. [Measured]

| Test | Result | Verdict |
|---|---|---|
| Step position | MAE 0.0104 px (p95 0.032) | pass |
| Step width, 10-90% | relative MAE 5.1% | pass |
| Thin line center | MAE 0.0176 px | pass |
| Thin line width | relative MAE 14.3% | exploratory |
| Known jitter, 0.15 px amplitude | residual 0.0092 px | pass |
| Double edge, 60/40 at 2 px | detected, separation 1.73 px | pass |
| Ghost, 30/70 at 2 px | not resolved | sensitivity limit |

All values in this table are [Measured]. Position and jitter are reliable at 0.01 px; thin-line width is descriptive only. [Measured] The detector sees a 60/40 double edge at 2 px but misses a 30% ghost at 2 px, so absence of a detected ghost is not proof that none exists. [Estimate]

## Results

Median absolute edge error and frame-to-frame jump, in pixels, for the 4K clips. [Measured]

| Clip | HUD fps | 180-360 px/s (error / jump) | 360-720 px/s (error / jump) |
|---|---:|---|---|
| TAA 4K | 40 | 0.442 / 0.065 | 0.458 / 0.063 |
| FSR4-SOLIZ 4K | 33 | 0.449 / 0.068 | 0.532 / 0.098 |
| FSR4 4K | 29 | 0.507 / 0.096 | 0.611 / 0.092 |

All values in this table are [Measured]. In both fast bands FSR4 4K has a higher frame-to-frame edge jump than TAA, 48% above at 180-360 px/s and 46% above at 360-720 px/s. [Measured] Its absolute error is the largest at 360-720 px/s (0.611 against 0.458 px, 33% higher). [Measured]

At 360-720 px/s SOLIZ has a larger jump than FSR4 (0.098 against 0.092 px) but lower absolute error (0.532 against 0.611 px). [Measured] TAA is most stable in both bands, but its jump advantage over FSR4 is 0.03 px, small against scene and cadence noise. [Estimate]

1440p separates less: FSR4 has higher median absolute error than SOLIZ and TAA, but the 360-720 px/s jump is nearly identical across paths (0.062 to 0.066 px), and its 15-track total does not support a ranking. [Measured]

Slow pans below 90 px/s are not covered: each clip has only 13 to 38 intervals across the two bins below 90 px/s. [Measured] None supports a controlled slow pan, so the reported slow-pan shimmer remains untested. [Estimate]

## What the numbers do and do not show

The 4K clips are 1920x1088 captures of 4K output. [Measured] Decimation removes or attenuates features of one to two native 4K pixels, the scale where aliasing and edge shimmer would live; the metric therefore describes instability that survives the downscale and cannot quantify native 4K aliasing. [Estimate]

Cadence is a second confound. [Estimate] HUD rates are 40 fps (TAA), 33 (SOLIZ) and 29 (FSR4). [Measured] At a lower frame rate the camera travels farther between frames, so the per-frame jump grows even if stability per unit time is unchanged. [Estimate] A controlled comparison needs matched frame rates. [Estimate]

The experiment lacks same-shot pairs: clips cover the same locations but differ in angle, time, wind, pose and pan speed. [Measured] Scene content and motion blur therefore contribute to every difference. [Estimate] Consecutive frames are not independent; medians are descriptive, with no formal significance claimed. [Estimate]

## Integration: what remains

The log records TAA in RUN state in all 667 windows, with zero skipped dispatches. [Measured] Code inspection shows FSR4 reads render-resolution color, the same image the TAA reads, and writes over the TAA output; the accumulated result is discarded. [Measured] Double accumulation of TAA and FSR4 is therefore ruled out for this build. [Measured]

Three candidates remain as hypotheses:

- **Negated jitter axes.** The integration negates both axes by default. [Measured] A wrong sign or phase shifts the sample grid by twice the jitter and can make edges vibrate. [Hypothesis] The author documents it as a deliberate reduction of ghosting and flicker. [Measured]
- **History resets.** The log has 63 resets in 410 chain windows: 381 with none, 29 with one to eleven. [Measured] A reset discards history and can produce a non-accumulated frame. [Hypothesis] Without per-reset timestamps, resets cannot be correlated with clips. [Measured]
- **No reactive mask.** The binding set has color, depth, motion, jitter and exposure but no reactive mask. [Measured] Thin geometry and occlusion boundaries are the expected ghosting sites without one. [Hypothesis] The directed detector found no thick, systematic ghosting; weak ghosts below sensitivity cannot be excluded. [Estimate]

## Limitations

- Resolution: 1920x1088 capture of 1440p and 4K output; no native 4K measurement. [Measured]
- Cadence: 29, 33 and 40 fps across modes; per-frame metrics include step size. [Measured]
- Sampling: one clip per mode; 14 to 55 tracks per reported bin; 5 to 20 intervals per slow bin. [Measured]
- Dependence: consecutive frames are correlated; medians are descriptive. [Estimate]
- HDR: decoded to 8 bits (relative metrics). [Measured]
- Ghosting: the detector misses a 30% edge at 2 px. [Measured]

## Conclusion

The edge metric supports greater temporal edge instability in FSR4 than TAA during fast camera motion: the median frame-to-frame edge jump is 46-48% higher at 4K output. [Measured] The effect is modest, 0.03 px per frame, and confounded by cadence and scene differences. [Estimate] The material cannot demonstrate a native 4K aliasing defect, because the capture is 1080p. [Estimate] A controlled A/B at matched frame rate and identical path, ideally native 4K, is required before assigning a visual defect to FSR4. [Hypothesis] Jitter sign is the first integration candidate to test, then history resets and the reactive mask. [Hypothesis]

## Data and code behind this note

`telemetry/edge/summary.json` holds the per-clip, per-bin statistics; `telemetry/edge/*_intervals.csv` are the accepted intervals; `telemetry/edge/metric_validation.json` is the synthetic test result. The scripts are `tools/edge_temporal.py` and `tools/validate_edge_metric.py`. The jitter and history claims come from `native/m3b3/fsr4/fsr4_f4.inc` and the fork's own documentation, not from this dataset.
