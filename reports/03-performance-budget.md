# GTA VI on Base PS5: Performance Budget and Output Chains

**Date:** 10 December 2026. **Status:** published with v0.1.  
**Authors:** La Banda del Patio (Alejandro, with AI assistance)  
**Scope:** GTA VI (01.002.001), base PS5, firmware 12.02, 1080p render, HDR output. This note covers measured GPU block costs and frame-budget arithmetic, not image quality.

**Labels:** [Measured] instrumentation or an author-reported measurement; [Estimate] arithmetic from measured values; [Hypothesis] an untested mechanism.

## Summary

- [Measured] TAA costs 1.5 ms at 1440p output and 3.3 ms at 2160p. FSR4-SOLIZ (student S3, 13 kernels) adds 2.15 ms and 4.4–4.5 ms; full FSR4 (teacher P5h, 14 kernels) adds 4.05 ms and 8.6 ms.
- [Measured] At 4K, full FSR4 costs 4.2 ms more than SOLIZ and frame time rises 4.18 ms (33 to 29 fps): the path is GPU-bound.
- [Estimate] The derived 4K base frame with TAA is about 25.9 ms against a 25.0 ms budget for 40 fps. That 0.9 ms difference is smaller than the resolution of the sampled FPS, so treat the two as equal: the base frame alone is already at the 40 fps limit. Adding 4.4–8.6 ms of upscaler cannot fit under either value. The 25.9 ms is derived from the neural-mode FPS minus the measured upscaler cost, not a direct TAA 4K measurement.
- [Measured] The ps5-mvfg documentation reports 28.9 real plus 28.6 generated fps in 40→120 at 1440p over 228 seconds, and its AUTO preset on base PS5 selects 30→60. "40 FPS sustained" is not stable here.

## 1. Output chains: what "4K" means

[Measured] Render and output are separate. In this experiment, the game renders at 1920×1080 in every mode. Output 4K makes the post chain 3840×2160; Output 1440P keeps it 2560×1440. TAA, and FSR4 when enabled, upscale the 1080p render to that size.

[Measured] FSR4 runs after TAA, overwrites its output before post-processing and the HUD, and is included in final-frame captures. The frame cost includes both TAA and FSR4.

[Measured] Output 1440P is scaled 1.5× by the system to a 3840×2160 canvas for display and 4K JPEG capture. A 4K JPEG proves a 4K canvas, not a 2160p render or post chain. With Output 4K the post chain is 2160p; the render is still 1080p.

[Measured] The pipeline order is:

```
1080p render
   -> game TAA (1.5 ms at 1440p / 3.3 ms at 2160p)
   -> FSR4 overwrite (2.15–8.6 ms, by model and output)
   -> post-processing -> HUD / UI -> present
```

## 2. Measured block costs

| Block | 1080p → 1440p | 1080p → 2160p | Basis |
|---|---:|---:|---|
| Game TAA | 1.5 ms | 3.3 ms | [Measured] |
| FSR4-SOLIZ (student S3, 13 kernels) | 2.15 ms | 4.4–4.5 ms | [Measured] |
| FSR4 full (teacher P5h, 14 kernels) | 4.05 ms | 8.6 ms | [Measured] |

[Measured] These are block costs, not whole-frame times; geometry, shadows, lighting, post, and UI are separate. Because TAA still runs, the 4K upscaler total is [Estimate] 7.7–7.8 ms for SOLIZ and 11.9 ms for full FSR4.

[Measured] The 286 MiB FSR4 reservation covers the 4K chains (269.8 MiB SOLIZ, 238.4 MiB full), as documented in the fork's README. The fork also states that 40 LOCK cannot hold FSR4 plus two generated frames.

## 3. Frame budget

[Estimate] The budgets are 25.0 ms at 40 fps, 33.3 ms at 30 fps, and 16.7 ms at 60 fps.

[Estimate] The derived 4K TAA frame is about 25.9 ms: SOLIZ at 33 fps gives 30.30 ms minus 4.4–4.5 ms; full FSR4 at 29 fps gives 34.48 ms minus 8.6 ms. Both derivations land at 25.88–25.90 ms.

[Measured] Full versus SOLIZ at 4K adds 4.2 ms of block cost and 4.18 ms of frame time (33 to 29 fps). GPU work, not the frame-rate lock, sets the result.

[Estimate] SOLIZ at 4K totals about 30.3 ms, full FSR4 about 34.5 ms; both exceed 25.0 ms. TAA at 4K is about 25.9 ms, already above the 40 fps budget.

[Measured] "40 LOCK 120HZ" is a 40 fps ceiling and a 120 Hz output, not frame generation. At 29–33 fps the output repeats frames; it does not show 120 unique frames per second.

[Estimate] At 1440p the totals depend on the scene, and the earlier 22.9 ms for SOLIZ left out the TAA pass that still runs. Light scene: TAA 22.3 ms, SOLIZ 24.4 ms, full FSR4 26.3 ms. Continuous scene, derived from the measured 38.9 fps median for SOLIZ: base 22.0 ms, TAA 23.5 ms, SOLIZ 25.7 ms, full FSR4 27.6 ms. Only TAA stays under 25.0 ms in both; SOLIZ fits in the light scene and misses 40 fps by 0.65 ms in the continuous one.

## 4. The 40 FPS correction

[Measured] The `ps5-mvfg` documentation (`docs/technical.md`) reports a 228-second base-PS5 run on firmware 11.40: 40→120 at 1440p with 28.9 real and 28.6 generated fps. The real rate is below the 40 fps label.

[Measured] Its AUTO preset on base PS5 selects 30→60, not 40→120.

[Measured] The FSR4 experiment's 40/40/38/29/33/40 figures are seven HUD samples from short clips, not a continuous benchmark.

[Estimate] A stable 40 fps needs the whole frame under 25.0 ms in the heaviest scene. At 4K, TAA alone is 25.9 ms; at 1440p in the continuous scene, TAA leaves 1.5 ms and SOLIZ leaves none, which is why 40 reads as a light-scene cap.

[Measured] ViceTuner documents the PS5 VRR range as 48–120 Hz. 40 fps is below it, so it needs LFC or frame generation to 80/120 output.

## 5. What fits

Table values are [Estimate]. "Fits" compares them with 25.0 ms for 40 fps and 33.3 ms for 30→60.

| Target | 1440p, light scene | 1440p, continuous scene | 2160p output |
|---|---|---|---|
| 40 fps, TAA | 22.3 ms, fits [Estimate] | 23.5 ms, fits [Estimate] | 25.9 ms, over [Estimate] |
| 40 fps, SOLIZ | 24.4 ms, fits [Estimate] | 25.7 ms, over by 0.65 ms [Estimate] | 30.3 ms, over [Estimate] |
| 40 fps, full FSR4 | 26.3 ms, over [Estimate] | 27.6 ms, over [Estimate] | 34.5 ms, over [Estimate] |
| 30→60, TAA + FG | 24.2–24.7 ms, fits [Estimate] | - | 27.8–28.3 ms, fits [Estimate] |

[Estimate] The stable 4K combination is 30→60 with TAA and the reported 1.9–2.4 ms frame-generation block: 25.9 + 1.9–2.4 = 27.8–28.3 ms, leaving 5.0–5.5 ms under 33.3 ms. This assumes the base frame stays near 26 ms; if the game fills 33.3 ms with quality or dynamic resolution, the margin disappears.

[Estimate] At 4K, 30→60 with SOLIZ is marginal: 32.2–32.7 ms, only 0.6–1.1 ms of margin. Full FSR4 does not fit: 36.4–36.9 ms.

[Estimate] For 40 fps, only 1440p with TAA fits in both scenes. SOLIZ fits in the light scene and misses the continuous one by 0.65 ms, which reads as "40 cap in a light scene", not a sustained 40. Full FSR4 at 1440p is over budget and 4K does not fit with any FSR4 model. LFC improves pacing but does not create the missing 0.65 ms; 40→120 has no measured margin either.

## 6. Limits

[Measured] The timings come from instrumented runs on one base PS5, in a light scene, without continuous telemetry, 1% lows, or per-capture state logs.

[Estimate] Frame totals subtract measured block costs from observed frame rates and assume the rest of the frame is unchanged.

[Hypothesis] A heavier city scene, more effects, or higher quality can erase the 30→60 margin. "Fits" means in the measured scene, not everywhere.

[Measured] The 286 MiB reservation covers one FSR4 chain. 40 LOCK with FSR4 plus two generated frames was not tested.

## 7. Conclusion

[Estimate] At 4K, the base PS5 is GPU-bound in this test: the 4K frame with TAA already uses most of a 25 ms budget, and FSR4 adds 4.4–8.6 ms. The observed 29–33 fps is expected, not a lock failure.

[Measured] The author's 228-second run at 1440p reported 28.9 real fps in 40→120, and AUTO selects 30→60.

[Estimate] The stable target is 30→60 at 4K with TAA and 1.9–2.4 ms of frame generation, if the base stays near 26 ms. 40 fps is a light-scene 1440p cap. Full FSR4 is a 1440p 30→60 or experimental option, not 4K 40.

This note contains text and figures only. No binaries, model weights, or third-party code are redistributed.
