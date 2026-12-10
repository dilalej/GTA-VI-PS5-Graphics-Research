# Licensing

This repository mixes material with different rights. The table is the
authoritative summary; the full licence texts are in `LICENSE`,
`LICENSE-CODE` and `LICENSE-GPL-3.0`.

| Material | Licence | What it covers |
|---|---|---|
| Text, reports, charts, diagrams and measurement data | CC BY 4.0 | Our original writing, our charts and the numbers we measured. |
| Analysis and report scripts in `tools/` | MIT | The Python files we wrote. |
| Experimental `.patch` files in `experimental-patches/` | GPL-3.0-or-later | Diffs against GPL-3.0-or-later code from ps5-mvfg / ps5-mvfg-fsr4. |
| Written test protocols in `experimental-patches/*.md` | CC BY 4.0 | Our test plans, not code. |
| Game screenshots, crops, video frames and clips | Not licensed by us | © Rockstar Games / Take-Two Interactive. Included for research, criticism and commentary only. |

## Game imagery

The screenshots, crops and video frames are captures of Grand Theft Auto VI.
The game and its imagery are owned by Rockstar Games and Take-Two Interactive.
We do not grant a CC BY or MIT licence over them. We include selected stills
and six captured clips, 30-37 s each, for research, criticism and commentary. If you reuse them,
you must make your own fair-use or quotation assessment and keep the
attribution. The full-resolution originals and the six clips as captured are not part
of the CC BY grant; see `ACKNOWLEDGEMENTS.md`.

If the rights holder objects, the media will be removed and the measurements
will stand on their own. You can contact the maintainer through the repository's
issue tracker.

## Scripts

The Python files in `tools/` are MIT-licensed. They are research tools, not a
product. They come with no warranty and are not intended to modify a console.

## Patches

The two `.patch` files are diffs against GPL-3.0-or-later code. They are
licensed under GPL-3.0-or-later. They are experimental, have not been run on a
console by us, and are provided without warranty. No compiled payload is
distributed here. If you build and distribute a payload from them, you must
comply with the GPL-3.0-or-later, including source distribution for the whole
combined work. The two `.md` test protocols are text and fall under CC BY 4.0.

## What is not here

- FSR4 model weights (`v07 i8`, `ext/fsr4-leak`) or any other model weights.
- Payload binaries (`ps5-fg-f4x.elf`, `ps5-fg-tester.elf`, `vk.bin`,
  `module-f4x.bin`, `lossless-f4x.bin`) or any other ELF/PRX.
- Code or XML from VI-Patch (ZiZc3) or Eizovoid.
- The raw payload log with device paths or process identifiers; an aggregate
  is published instead.

## No warranty

The measurements describe one session on one console. They come with no
warranty of accuracy, fitness or safety. Nothing here is a recommendation to
install anything on your own console, and the authors accept no liability for a
console that is bricked, banned or simply unhappy.
