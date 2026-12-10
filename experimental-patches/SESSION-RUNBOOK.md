# One console session: SKIP TAA and jitter A/B

**Purpose:** produce the two measurements this study lacks, in one sitting, with the fewest possible variables. The detailed cells are in [`003-jitter-ab.md`](003-jitter-ab.md) and [`004-skip-4k-ab.md`](004-skip-4k-ab.md); this page is the order of operations, the clock and the checkpoints.

**Status:** not executed. Nothing on this page runs by itself.

## Before the console is free

| Item | Why | Check |
|---|---|---|
| Build `6d1132c` | Newest build we have seen with the keep-clear placer (`553c5ea`) plus the stats-bar fix. The version we measured, `3e20749`, is older and has no guard. | `git log --oneline -1 6d1132c` and confirm the release asset hash |
| No VI-Patch, ViceTuner or patch-system entries in the padding | The test is about TAA and jitter, not cave arbitration. A foreign cave confounds it and can crash. | Loader log: no `code cave NOT EMPTY`, no `placed without keeping clear` |
| Log strings still present | The protocols quote exact lines. A rename silently breaks the analysis. | `grep -F "15 s TAA skip:"` and `"15 s pacing: real"` in `native/m3b3/fsr4/fsr4_f4.inc` |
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
