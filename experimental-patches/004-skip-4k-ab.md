# 004 - SKIP TAA A/B at 4K

**Goal:** measure the real saving from SKIP at 4K (expected 3.3 ms) and its effects on the image: history, alpha, other outputs and shimmer.
**Status:** protocol only. Not executed. Nothing here touches a console by itself.

## Design

- **Build:** `6d1132c` (cave guard), or `3e20749` only if no VI-Patch, ViceTuner or patch-system code sits in the padding.
- **Modes:** FSR4-SOLIZ and full FSR4, one per block. 1080p render, 4K output.
- **TAA:** RUN (control) against SKIP (`/data/ps5-fg-fsr4-skip-taa`).
- **FG:** OFF. **Sharpness and Color:** OFF. **Jitter:** the winner of 003; if 003 has not been run, `BOTH FLIPPED`, and record that.
- **FPS:** first `UNLOCK 120HZ` to see the raw cost, then `40 LOCK 120HZ` to see whether pacing holds.
- **Windows:** 30 s of measurement plus 5 s of settling; ABBA per pair; 2 screening pairs and 6 confirmation pairs.
- **Scenes:** driving (car and shadows), foliage and HUD (minimap, text), RUN to SKIP to RUN transition.

## What is measured

| Signal | Log | Expected |
|---|---|---|
| Real TAA cost | `15 s: chain ... TAA 3.3 ms` | SKIP: about 0 ms |
| Chain cost | `15 s: chain ... GPU 4.4-4.5 ms` (SOLIZ) / `8.6` (FULL) | Unchanged |
| Total | `upscaler_total_ms` (TAA plus chain) | SKIP: 7.8 down to 4.4-4.5 |
| FPS | `15 s pacing: real ...` | SOLIZ 33 to 37-38; FULL 29 to about 32 |
| Skip active | `15 s TAA skip: ... SKIP ... frames with the TAA's dispatches skipped N` | N above 0 and roughly every frame with a block |
| Rejections | `frames with our block where the TAA still ran ...` | 0 on the normal path; if above 0, read `SKIP: NOT patched` |
| History | SKIP to RUN transition | Ghosting for 1 s or less; if longer, patch 002 is needed |
| Alpha | HUD, text, glass, particles | No stale alpha; if it appears, do not publish SKIP as safe |
| Shimmer | Slow 4K pan | Must not get worse than RUN; if it does, the saving is not free |

## Lines that force an abort

- `15 s TAA skip: ... RUN ... skipped 0` with SKIP enabled: the switch was not read or the block did not enter.
- `frames with our block where the TAA still ran ...` above 10%: the signature does not pass the list, so this is not a clean SKIP.
- `taa_ms` above 0.5 ms with SKIP: only part of it was skipped.
- Crash, CE-108255, black screen, hang or `NO ROOM` in the loader.
- Ghosting longer than 1-2 s at the transition, or clearly stale alpha in HUD or text.
- `real_fps` drops by more than 2 FPS against RUN: the cost is being paid somewhere else.

## Arithmetic that has to come out

- SOLIZ 4K: 30.3 ms - 3.3 = 27.0 ms, which is **37.0 FPS**. If it lands at 33-34, either TAA was not skipped or the cost was not 3.3 ms.
- FULL 4K: 34.5 ms - 3.3 = 31.2 ms, which is **32.0 FPS**. Same reading if it lands at 29-30.
- SOLIZ is left **~2.0 ms** short of 25 ms; FULL, **~6.2 ms**. SKIP alone does not reach 40.
- If SOLIZ+SKIP reaches 37 or more and shimmer does not worsen, the next test is to find 2 ms elsewhere (barriers, RCAS, exposure), not to lower the render resolution.

## Afterwards

- If SKIP works and SOLIZ 4K lands at 37-38, test patch 002 (history reset) and the 003 jitter matrix before proposing any default.
- If SKIP works but shimmer or alpha gets worse, keep SKIP as a documented performance mode, not as a general recommendation.
- If SKIP does not work, save `SKIP: NOT patched` and compare the signature against 01.002.003; do not change the build blindly.
