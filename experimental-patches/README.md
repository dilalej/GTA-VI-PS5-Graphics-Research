# Experimental patches and test protocols

**Nothing here has been run on a console by us, and nothing has been sent upstream.** The validation status of each file is stated below, exactly.

These are diffs against the `ps5-mvfg-fsr4` tree, which is GPL-3.0-or-later. The `.patch` files are therefore distributed under GPL-3.0-or-later; the `.md` test protocols are text and fall under CC BY 4.0. They are published so a maintainer or another tester can review the idea without us claiming a fix.

| File | What it does | Validation status |
|---|---|---|
| `001-cave-keep-clear-vicetuner.patch` | Reserves the address block used by ViceTuner's small eboot hooks so the FSR4 thread blob is placed before them instead of on top. Opt-in through a marker file, no change to the default layout. | **Compiles.** Loader ELF 23,000,600 bytes, SHA-256 `fadca2b6...`. **Not loaded on a console.** |
| `002-skip-taa-history-reset.patch` | After SKIP goes back to RUN, or FSR4 goes back to game TAA, resets the game's TAA history once so it does not start from a stale accumulation. Opt-in through its own marker file. | **`git apply --check` passes.** Module not compiled with it. **Not measured.** |
| `003-jitter-ab.md` | Protocol: four jitter sign settings x 4K, with SKIP on and one control cell with it off. | Protocol only. **Not executed.** |
| `SESSION-RUNBOOK.md` | Order of operations, clock, per-cell routine and stop rules to run 003 and 004 in one console session. | Planning only. **Not executed.** |
| `005-split-reghook.patch` | Splits the 3,877 B launch hook into `reg_entry` (2,692 B) and `hook2` (677 B) so it fits beside a minimal VI-Patch set and ViceTuner. Opt-in through `/data/ps5-fg-split-reghook`; without the marker the layout is unchanged, and with no room for the second piece the game check refuses before writing anything. | **Compiles** with the PS5 toolchain (`-Werror` on the four touched files). `git apply --check` on `6072cb8`, cave layout, PSP and hook firmware tests PASS, placement probe reproduces the profile A map. **Not loaded on a console.** |
| `004-skip-4k-ab.md` | Protocol: RUN against SKIP at 4K, same scene, three passes, with the log lines to record and the abort conditions. | Protocol only. **Not executed.** |

## Why 001 exists

The thread blob at `0x8F6B000-0x8F6B814` overlaps ViceTuner's cave block at `0x8F6B400-0x8F6B62F`, and the build tested in this study (`3e20749`) has no guard for it. The later `553c5ea` addresses cave layout but does not know about ViceTuner. A hard overlap in a payload layout is the kind of thing that produces an unexplained crash 40 seconds into play, so the fix belongs before the upscaler is combined with anything else.

## Why 002 is only a hypothesis

SKIP removes the TAA dispatches from the frame. When SKIP is turned off again, the game's TAA history describes a frame sequence that no longer matches what is on screen. Resetting it once is the obvious repair, but "obvious" is not "measured", and the history byte was read from the module rather than validated in a running game. Treat it as a proposal.

## How to use a protocol

The `.md` files are written for a human at the console and are deliberately conservative: one build for all cells, one variable per row, explicit abort conditions. They exist so that the next session produces the data this study lacks, not so that someone reproduces our uncertainty.
