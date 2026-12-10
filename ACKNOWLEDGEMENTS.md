# Acknowledgements

## People

**Alejandro** designed and ran the experiment, captured every screenshot and clip, and set the direction. This repository exists because he wanted the results published even where they undermine the original conclusion.

The measurements, corrections and text were produced with AI assistance from the "La Banda del Patio" agent team: coordination and consolidation, technical analysis, performance verification, temporal analysis, critical review and licence audit. The original ten-page report and the experimental design were drafted with ChatGPT, and that original is preserved unmodified in `reports/archive/`.

We state this plainly because a reader deserves to know how the work was made. AI assistance is not a reason to distrust a measurement, and it is not a reason to trust one either. The evidence is what counts, and the evidence is here.

## Projects studied

None of these projects is affiliated with this repository, and none of them endorses it. Where we say something critical, it is an observation about a build, not about the people.

| Project | Author | Licence | Relationship to this work |
|---|---|---|---|
| [`Swordpdf/ps5-mvfg`](https://github.com/Swordpdf/ps5-mvfg) | Swordpdf | GPL-3.0 | Frame generation and the base payload that the FSR4 port builds on. Not redistributed here. |
| [`windystrife/ps5-mvfg-fsr4`](https://github.com/windystrife/ps5-mvfg-fsr4) | windystrife | GPL-3.0 | The FSR4-Lite research port. The build under test (`3e20749`) comes from here. Not redistributed. |
| [`HSgod/ps5-fpsunlocker-gta6`](https://github.com/HSgod/ps5-fpsunlocker-gta6) (ViceTuner) | HSgod | GPL-3.0 | FPS unlock, VRR LFC and frame generation. Relevant because its cave block overlaps the FSR4 thread blob. Not redistributed. |
| [`ZiZc3/VI-Patch`](https://github.com/ZiZc3/VI-Patch) | ZiZc3 | **No licence declared** | Game patches referenced in integration planning. **No code, XML or byte patch from this project is included or redistributed here.** |
| [`amithm3/Amalgam`](https://github.com/amithm3/Amalgam) | amithm3 | GPL-3.0 | Holds a specific written permission to reuse five VI-Patch byte patches. That permission is theirs and does not extend to us. |

## Technology notices

- **AMD FidelityFX Super Resolution** is AMD technology. The model weights used by the FSR4 port are **not** included in this repository; we publish measurements of a run, not the software that produced it.
- **PlayStation 5** and **GTA VI** are trademarks of Sony Interactive Entertainment and Rockstar Games respectively. This is independent research by a player, not affiliated with, sponsored by or endorsed by either company. Game footage remains Rockstar's; it is reproduced for criticism and measurement, and the licence on our text and numbers does not extend to it.
- The metric and analysis scripts in `tools/` were written for this project. Where an idea came from published work, the report cites it rather than copying code.

## What we deliberately do not ship

Payload binaries, model weights, third-party patch code, third-party XML, and the raw device log. If you want to reproduce the measurement, you need the same public build and the same scene; the tools here will do the arithmetic on your captures.
