# Video evidence

Six gameplay clips, about 455 MB in total, recorded with the PS5 system capture at 1920x1088 VP9, 10-bit HDR, about 59.94 fps. They ship as release assets because they are far too heavy for git history.

| # | Clip | Declared mode | Output | Duration | Size |
|---|---|---|---|---|---|
| 1 | `01_TAA_1440p.webm` | TAA | 1440p | 36.8 s | 84.2 MB |
| 2 | `02_FSR4-SOLIZ_1440p.webm` | SOLIZ | 1440p | 35.9 s | 82.1 MB |
| 3 | `03_FSR4_1440p.webm` | Full FSR4 | 1440p | 33.9 s | 78.1 MB |
| 4 | `04_FSR4_4K.webm` | Full FSR4 | 4K | 30.7 s | 69.7 MB |
| 5 | `05_FSR4-SOLIZ_4K.webm` | SOLIZ | 4K | 30.7 s | 70.6 MB |
| 6 | `06_TAA_4K.webm` | TAA | 4K | 30.5 s | 70.6 MB |

Hashes are in `telemetry/VIDEO-MANIFEST.json` and `telemetry/SHA256SUMS.txt`.

## Before you read anything into a clip

- The files are **1080p-class**. A 4K clip arrives downscaled about 2x, a 1440p clip about 1.33x. Fine 4K edges are gone.
- Modes are **declared**, in chronological order, not embedded in the file.
- The 4K neural clips run at 33 and 29 FPS against 40 for TAA 4K, so motion smoothness differs for reasons unrelated to image reconstruction.
- Clip 3 pauses at about 31 s (pause menu). The moving bins in the metrics exclude static holds.
- The pans are manual. Speed varies, and no two clips follow an identical path.

## Frames extracted for the report

`comparisons/screenshots/temporal/` holds, per clip, a contact sheet, a timeline strip, the HUD sheet and a matched-angle roof view. Those are the images the temporal analysis actually measured.

## What to look for, and what not to

Look for: edge crawl during fast pans at 4K, behaviour of thin geometry (cables, fences, awnings), and whether the game's HUD stays stable.

Do not conclude: "mode X is sharper". Playback scaling, the browser's own upscaler and the 1080p encode all sit between your eyes and the frame.
