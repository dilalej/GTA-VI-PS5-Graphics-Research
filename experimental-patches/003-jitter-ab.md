# 003 - Jitter sign A/B at 4K

**Goal:** find out whether the shimmer seen at 4K comes from the jitter with both axes negated, rather than from the FSR4 chain.
**Status:** protocol only. Not executed. Nothing here touches a console by itself.

## Design

- **Build:** one build for every cell. `6d1132c` preferred (it has the cave guard). If `3e20749` is used (the build of the study), then no VI-Patch, no ViceTuner and no code entries from the patch system in the padding.
- **Mode:** FSR4-SOLIZ, 1080p render, 4K output, FG OFF, Sharpness OFF, Color OFF.
- **SKIP TAA:** ON for all cells, which removes TAA smoothing and exposes the FSR4 shimmer. One control cell with SKIP OFF.
- **Jitter:** the four rows of the menu, one per cell:
  1. `BOTH FLIPPED` (default; `/data/ps5-fg-fsr4-jit-game` absent, `-jit-x`/`-jit-y` absent)
  2. `GAME` (`/data/ps5-fg-fsr4-jit-game`)
  3. `X FLIPPED` (`/data/ps5-fg-fsr4-jit-x`)
  4. `Y FLIPPED` (`/data/ps5-fg-fsr4-jit-y`)
- **Scene:** fixed 20 s route with a slow 4K pan, including foliage, cables and roof, road text, HUD and a moving car. Repeat with a 10 s static pose.
- **Order:** ABBA per mode, 2 pairs per mode (4 windows of 20 s). One session only; if the build changes, repeat everything.

## What is measured

| Signal | How | Success |
|---|---|---|
| Edge shimmer | 0-3 score on cables, roof, text, palms; same observer, same route | One mode drops by 1 point or more without raising ghosting |
| Ghosting | 0-3 score on car, shadows, HUD | Does not rise against `BOTH FLIPPED` |
| Temporal stability | `tools/analyze_motion.py` on the clip, 12-25 px bins | One mode lowers the residual by 10% or more |
| Effective jitter | Log `jitter phase:` and `jitter in the UBO` | Confirms the UBO sign changes between cells |
| FPS and GPU | `15 s pacing:` and `15 s: chain` | No drop above 1 FPS between cells |

## Log lines that decide

- `jitter phase: apply ... | before: counter ... jitter +x +y | after: ... | ... UBO jitter +x +y` confirms the applied sign.
- `15 s: chain ...` gives the chain cost; it must not change with the sign.
- `15 s TAA skip: ... SKIP ...` confirms that TAA is skipped.
- `15 s pacing: real ...` gives the FPS of the cell.

## Abort conditions

- Crash, CE-108255, black screen or hang.
- `jitter in the UBO` does not change between cells: the switch is not being read, stop.
- `GAME` produces severe ghosting in every scene: the negated default was right, close the hypothesis.
- The same route and speed cannot be maintained: the visual comparison is worthless.

## Expected outcome

- If `GAME` wins at 4K, the "both negated" default is wrong for 4K. Propose a per-output default (4K `GAME`, 1440p `BOTH FLIPPED`) and repeat the SKIP/RUN comparison.
- If `BOTH FLIPPED` still wins, the shimmer is not the sign. Look at history, alpha and TAA RUN, and leave the default alone.
- If `X` or `Y` wins, one axis is wrong: a convention bug, not a model quality problem.
