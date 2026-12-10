# Changelog

All dates are 2026.

## v0.1.9 - 10 December 2026

- Added `experimental-patches/005-split-reghook.patch` (SHA-256 `9f65ff72…0d7313`): opt-in split of the 3,877 B launch hook into 2,692 B + 677 B, which lets a minimal VI-Patch set and ViceTuner share the padding. Without the marker the layout is byte-for-byte the old one; if the second piece has no room, the game check refuses before writing.
- Validation: `git apply --check` on `6072cb8`, cave layout and PSP tests PASS, the firmware test's new section 8 passes, and the placement probe reproduces reg_entry `0x8F6A040`, hook2 `0x8F6B000`, threadblob `0x8F6B680`.
- Not loaded on a console. The four touched translation units compile with the PS5 toolchain and `-Werror`; the full payload link needs assets this machine does not have.

## v0.1.8 - 10 December 2026

- Added `tools/analyze_session.py` and its 11 synthetic tests: ABBA matching, FPS and cost deltas with sample SD, missing lines, broken order, double variable, mode change, invalid SKIP cells, and the jitter bins with the cadence control. Standard library only.
- The session runbook now says how to keep the log groupable: the payload writes one line every 15 s and has no cell delimiter, so each cell must hold the same number of windows.
- Tested on synthetic logs only; no console session has been analysed yet.

## v0.1.7 - 10 December 2026

- The register hook is not one indivisible block: rebuilt from source it is `reg_entry` 2,692 B, 508 B of alignment padding and `hook2` 677 B, with no relocations and no RIP-relative operands. Split, the minimal VI-Patch plus ViceTuner combination fits the padding, where one 3,877 B piece did not.
- `COMPATIBILITY.md` gains that row and the evidence behind it. Host placement only: the patch that writes the two pieces has not run on a console.

## v0.1.6 - 10 December 2026

- Corrected the 1440p frame budget in `reports/03-performance-budget.md`: the published 22.9 ms for SOLIZ left out the TAA pass that still runs. Light scene 24.4 ms, continuous scene 25.7 ms against a 25.0 ms budget, so 40 fps at 1440p is a light-scene cap, not a sustained rate. TAA at 1440p stays at 23.5 ms and fits.
- The 38.9 fps continuous median was already in the README and the PDF (page 7); no figure in the PDF is affected, so it is unchanged.
- Tag `v0.1.6`.

## v0.1.5 - 10 December 2026

- `COMPATIBILITY.md` now carries what the project's own placer does with each combination, run on the host: a clean game and a clean game plus ViceTuner fit; minimal VI-Patch fits alone; minimal VI-Patch plus ViceTuner is refused because the largest gap is 2,937 B for a 3,877 B hook; a full VI-Patch set never fits.
- Corrected our own earlier statement that "a small subset can": it can, but not alongside ViceTuner.
- No console test, no measurement changed, no PDF changed.

## v0.1.4 - 10 December 2026

Corrections from an independent review of v0.1.3, all of them ours.

- `SESSION-RUNBOOK.md` no longer implies a release exists for `6d1132c` (it does not) and no longer says `3e20749` has no placer: `cave_layout.h` v0.6 is already in it. The runbook now explains why `6072cb8` is avoided for that session and names the loader log strings that the fork actually writes.
- `COMPATIBILITY.md`: line numbers for `CL_LO`/`CL_HI` corrected to `:20`/`:21`, Freecam to 945 B, Gyro to 458 B of a 464 B range, and the hook/thread-blob citations split into address and size.
- The six clips now hang off the immutable tag `evidence-v1`, so fixing a document no longer moves the download URLs. `v0.1.1`, `v0.1.2`, `v0.1.3` and `v0.1.4` are fixed tags; `v0.1` is a legacy alias frozen at `v0.1.3`.
- No measurement changed, no PDF changed.

## v0.1.3 - 10 December 2026

- Added `integration/COMPATIBILITY.md`: the eboot's 11,520-byte text padding, the ranges frame generation, VI-Patch and ViceTuner claim, and which combinations cannot coexist, each address with `file:line`.
- Added `experimental-patches/SESSION-RUNBOOK.md`: one-hour console session that runs the SKIP TAA and jitter protocols, with prerequisites, per-cell routine and stop rules.
- No measurement changed, no PDF changed.

## v0.1.2 - 10 December 2026

- `build_report_v2.py` no longer skips missing figures: it stops and lists them, so a 116 KB report without images cannot be produced silently.
- The `capture-data/` layout in both READMEs now lists all seven originals, the seven crops used as figures, `videos/roof-matched-angle.jpg`, and `motion-metrics.json`, with copy commands that work from a clean clone.
- `build_report_v2.py` also accepts `motion-metrics.json` at the root of `capture-data/`, as shipped in `telemetry/`, so the PDF builds without the clips.
- Hash wording made exact: 7/7 images verify from a clean clone, 13/13 once the six release clips are downloaded.
- Licence wording made exact: "six captured clips, 30-37 s each" instead of "short excerpts" and "full-length gameplay".
- Rebuilt PDF: byte-identical text on 11/11 pages.

## v0.1.1 - 10 December 2026

Corrections found by the publication gate after v0.1 went live. Same tag, new commits.

- Fixed the continuous-telemetry row mapping: 38.9 is SOLIZ 1440p (n=30) and 32.2 is SOLIZ 4K (n=20); TAA 1440p has no continuous median in this set. Full FSR4 1440p does not sit at the 40 cap.
- Fixed 13/16, not 16/16, for the TAA 4K against TAA 1440p region count.
- Fixed the edge-width summary: 0.01 to 0.41 px narrower, and the 4K SOLIZ image is not the narrowest of the four in any element.
- Reworked the licensing: game imagery is not CC BY, and the mixed licence table is now authoritative.
- Added the missing third-party notices (AMD MIT, Kemerd, LPZ, PS Patch System, Rockstar/Take-Two).
- Published the missing telemetry (`motion-metrics.json`, `view-metrics.json`, `log_summary.json`, `telemetry/edge/`) and moved the four urban originals out of the forest folder.
- Made every script runnable with `--data` / `--videos` / `--out`, and translated the two test protocols to English.
- Added a licence notice to page 1 of the PDF.

## v0.1 - 10 December 2026

First public release: corrected FSR4 audit and audiovisual evidence.

**Published**

- Corrected 11-page technical report (`reports/FSR4_BASE_PS5_TECHNICAL_REPORT_v2.pdf`), including a page that lists every change from v1.
- The original v1 report, unmodified, in `reports/archive/`.
- Seven original 4K screenshots, four urban and three forest, plus aligned crop montages.
- Six short gameplay clips (30-37 s each, about 455 MB) as release assets, with SHA-256 hashes.
- Motion metrics, static metrics, video manifest, payload-log aggregate, and the sampled FPS summary.
- Eight measurement and report scripts, including two that fail a validation test and say so.
- Two experimental diffs and two test protocols, with honest validation status.

**Corrections carried by v0.1**

Three blocking, seven major and ten minor changes to the original report. The two that matter most:

- The FSR4 captures ran with **TAA RUN in 667 of 667 windows**, so the study compares TAA+FSR4 against TAA. SKIP was never tested.
- The +19.3% and +29.2% 4K temporal figures are **confounded with cadence** (33/29 FPS against 40). The matched-cadence values are +8.4% and -6.0%.

Also withdrawn: the v1 edge-width table, which had no generator and no raw data. Its own numbers contradicted the "detail" reading.

**Excluded from publication**

- Model weights and payload binaries from the projects studied.
- Code and XML from repositories without a redistribution licence.
- The raw payload log, which contains device-specific paths and process identifiers; an aggregate is published instead.
- Any device identifier, console path or process identifier. The tester's name is published with his agreement.

**Not done**

- SKIP TAA never executed.
- Jitter A/B never executed.
- No console was modified for this release, and no upstream issue or pull request was opened from it.

## Planned

- **v0.2** - SKIP TAA against RUN at 4K, with per-capture logging. This is the experiment that turns the cost estimate into a result.
- **v0.3** - Jitter A/B at 4K and the history-reset question.
- **v0.4** - Frame generation evaluation on a base PS5, if a frame-generation path for this build is available.
