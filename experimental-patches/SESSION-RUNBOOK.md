# One console session: SKIP TAA and jitter A/B

**Purpose:** produce the two measurements this study lacks, in one sitting, with the fewest possible variables. The detailed cells are in [`003-jitter-ab.md`](003-jitter-ab.md) and [`004-skip-4k-ab.md`](004-skip-4k-ab.md); this page is the order of operations, the clock and the checkpoints.

**Status:** not executed. Nothing on this page runs by itself.

## Before the console is free

| Item | Why | Check |
|---|---|---|
| Build `6d1132c`, compiled from source | It has the keep-clear placer (`553c5ea`) and the stats-bar crash fix, and it predates the graphics-pages pieces that `6072cb8` added to the same padding. **No release asset exists for this commit**; the one release, `fsr4-f4x-20261207`, does not point at it. The build this study measured, `3e20749`, already has `cave_layout.h` v0.6. | `git log --oneline -1 6d1132c`, then build with the project toolchain and record the ELF hash |
| Why not `6072cb8` | Current main adds the Graphics settings tab, the probe, and the Series S / Series X pieces to the same 11,520 B. That is exactly the cave pressure this session wants out of the way. | `git diff 6d1132c 6072cb8 -- native/one/cave.inc` |
| No VI-Patch, ViceTuner or patch-system entries in the padding | The test is about TAA and jitter, not cave arbitration. A foreign cave confounds it and can crash. | Loader log (`/data/ps5-framegen-logs/ps5-fg-loader.txt`): `code cave empty`, not `NOT EMPTY`, and no `code area: N bytes of the game's code padding are already in use` |
| Log strings still present | The protocols quote exact lines. A rename silently breaks the analysis. | `grep -F "15 s TAA skip:"` and `"15 s pacing: real"` in `native/m3b3/fsr4/fsr4_f4.inc`; the log itself is `/data/ps5-framegen-logs/ps5-fsr4-f4.txt` |
| Console reachable over FTP | Pull the log after each cell without touching the pad. | Login works, log path known |
| Capture path | Same as the study: 4K output and JPEG stills, 1080p60 video for motion | One test frame at 3840x2160 and one clip that decodes |
| Marker files | Each SKIP or jitter mode is a folder or file in `/data` | Menu shows the same state the file asks for |

## Session order and clock

Warm-up first, then the cheaper and more decisive experiment, then jitter.

| # | Block | Cells | Time |
|---|---|---|---|
| 0 | Boot, verify build and markers, one control frame | 1 | 5 min |
| 1 | `004` SKIP A/B, FSR4-SOLIZ | RUN, SKIP, SKIP, RUN (ABBA) | 12 min |
| 2 | `004` SKIP A/B, full FSR4 | RUN, SKIP, SKIP, RUN | 12 min |
| 3 | Break: check logs, decide whether block 2 data is usable | - | 5 min |
| 4 | `003` jitter, four settings | 2 pairs per setting | 15 min |
| 5 | Transition check: SKIP to RUN, ghosting window | 3 runs | 5 min |
| 6 | Pack: hashes, clips, log, notes | - | 5 min |

About 60 minutes of console time, with one exit point after block 3.

## Per-cell routine

1. Set markers, enter the game, drive the fixed route for 5 s to settle.
2. Record 30 s. Note the wall clock and the route position.
3. Pull the log line for the cell: `15 s TAA skip`, `15 s pacing: real`, chain cost.
4. Capture one JPEG and, for motion cells, one 20 s clip.
5. Change one variable only. If two change, the cell is void.

## Abort and stop rules

Abort the cell, keep the console: a log line missing, a marker not read, a `real_fps` swing above 2 FPS between cells of the same mode, or a frame that does not match the route.

Stop the session: crash, `CE-108255`, black screen, `NO ROOM`, `code cave NOT EMPTY`, or ghosting that survives a full second after SKIP goes back to RUN.

## What has to be true before publishing

- At least two complete pairs per cell, and the ABBA order respected.
- SKIP cells show `skipped` above zero and `where the TAA still ran` at zero, or the cell is labelled partial.
- Jitter cells log the applied sign, and the sign differs across cells.
- Every conclusion states the console, firmware, game version, build hash and the fact that it is one console.

Data from this session goes to `telemetry/` with hashes, and the report tags each number as measured, estimated or hypothesis, exactly as the rest of the repository does.

## Analysing it afterwards

`tools/analyze_session.py --log session.txt --out-dir session-out` turns the log into `session-analysis.csv` and `.md`: it matches ABBA blocks, computes FPS and cost deltas with sample SD, and flags missing lines, broken order, two variables in one step, and invalid SKIP cells. Add `--videos` and `--clip-map` to include the jitter cells.

The payload log has no cell delimiter, so the parser looks for k windows of A, k of B, k of B, k of A. Keep **exactly the same number of 15-second windows per cell** (two for a 30-second cell) and it will group them as intended; otherwise it reports the block as broken instead of guessing.
