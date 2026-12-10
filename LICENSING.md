# Licensing

This repository mixes three kinds of material, and they do not share one licence.

| Material | Licence | File |
|---|---|---|
| Text, reports, charts and screenshots | CC BY 4.0 | `LICENSE` |
| Analysis and report scripts | MIT | `LICENSE-CODE` |
| Experimental diffs in `experimental-patches/` | GPL-3.0 | `LICENSE-GPL-3.0` |

## Why the split

The text and the captures are ours; we are happy for anyone to reuse them with credit.

The scripts are ours too, and MIT is the least friction for reuse.

The two diffs patch the `ps5-mvfg-fsr4` tree, which is GPL-3.0. A diff against GPL-3.0 code is a derivative of it, so it carries GPL-3.0. If you apply them, the result is GPL-3.0, whatever you do with the rest of your build.

## What is not licensed here, because it is not here

- **Model weights** for FSR4, including the `v07 i8` teacher network. AMDs property. Not redistributed.
- **Payload binaries** from `ps5-mvfg`, `ps5-mvfg-fsr4` or ViceTuner. Available from their own repositories under their own licences.
- **Code or XML from VI-Patch.** That repository declares no licence, so nothing from it may be copied or redistributed. Loading a file on your own console and publishing it are different acts; we do neither.
- **The raw payload log**, which contains device-specific paths and process identifiers. An aggregate without identifiers is published instead.

## Game footage

The screenshots and clips are captures of GTA VI. The game, its artwork and its HUD remain the property of Rockstar Games. They are reproduced here for criticism, measurement and research, at the minimum resolution and length needed to support the claims, with no cutscenes, no story content and no assets extracted from the game files. Our CC BY 4.0 licence covers our own text, charts and measurements; it cannot and does not grant any right over Rockstar's material. If the rights holder objects, the media will be removed and the measurements will stand on their own.

## Attribution

If you reuse the data or the numbers, cite the repository and the version. If you reuse the metric definition, cite this repository and say which version of the metric you used, because a ratio of Gaussian residuals is easy to implement slightly differently and hard to compare across implementations.

## No warranty

The measurements describe one session on one console. They come with no warranty of accuracy, fitness or safety. Nothing here is a recommendation to install anything on your own console, and the authors accept no liability for a console that is bricked, banned or simply unhappy.
