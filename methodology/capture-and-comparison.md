# Methodology: capture and comparison

## 1. Hardware and software

| Item | Value | How we know |
|---|---|---|
| Console | Base PlayStation 5 | Reported by the tester; not independently inspected |
| Firmware | 12.02 | Reported |
| Game | GTA VI, PPSA38500, build 01.002.001 | Recorded earlier in the project |
| Upscaler build | F4x `3e20749`, SHA-256 `9b7d32b3...`, 40,472,240 B | Measured from the release artefact |
| Target | 40 FPS, 120 Hz output, frame generation off | Payload run mode, `40 LOCK 120HZ`, limiter 39.96 |
| Capture | PS5 system capture | Final framebuffer, therefore post-upscaler and post-HUD |

Two things we can state from logs rather than testimony: the FSR4 build hash, and that **TAA ran in all 667 logged windows**. Everything else about the session, including which mode each screenshot belongs to, is declared.

## 2. Static comparison

1. Four screenshots of the same urban location over 82 seconds, one per declared mode.
2. Images saved as 3840x2160 JPEG with identical quantization tables.
3. Alignment estimated with SIFT features plus RANSAC partial affine; translation under 0.084 px, scale 1.0000, rotation under 0.002 degrees.
4. Sixteen regions of interest chosen on structure (signage, foliage, vehicles, asphalt, metal) and cropped at native coordinates, so the metric is computed without resampling.
5. Ratio computed **within each pair**: SOLIZ 4K against TAA 4K, SOLIZ 1440p against TAA 1440p.
6. Median of the 16 paired ratios reported, with a bootstrap confidence interval over regions.

The forest set (three screenshots, changing camera, clouds and vegetation) is exploratory and is labelled as such everywhere.

## 3. Motion comparison

- Decode every fourth captured frame; exclude HUD and the player character.
- Track background features with forward/backward Lucas-Kanade at half resolution.
- RANSAC partial affine consensus; keep intervals with inlier fraction above 0.65 and median reprojection residual below 1.4 native pixels.
- Compare 24x24 high-pass patches around tracked points.
- Residual = RMS of the patch difference divided by pooled RMS high-pass energy.
- Stratify by tracked displacement, so a slow pan and a fast pan are not pooled.

Totals: 11,892 captured frames (about 198.4 s), 2,975 sampled, 2,962 tracked intervals, 2,025 accepted intervals, 250,630 local patch pairs.

Captured frames are not unique game frames, and intervals within a clip are not independent samples. Any comparison of counts across modes inherits that dependency.

## 4. Performance sampling

- Seven HUD reads per clip at fixed offsets (2, 6, 10, 14, 18, 22, 26 s).
- Continuous payload telemetry where available, which is why the two differ. The HUD is a smoothed readout; the log is per-block GPU timestamps.
- `40 LOCK` means the limiter sits at 39.96. A mode that reads 40 may have no headroom, negative or positive, and we therefore never use 40 as evidence of cost.

## 5. What would make this a controlled experiment

- Per-capture timestamps matched to the payload log, including the `inserted`/`applies` counters for the captured frame.
- Two modes captured in the same minute with the same camera path.
- Two or more independent runs per mode.
- One variable per comparison: SKIP on/off, jitter sign, output resolution.

None of those were done in this session. They are listed as next steps, not as future excuses.
