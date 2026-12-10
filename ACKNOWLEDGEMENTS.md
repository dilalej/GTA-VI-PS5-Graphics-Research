# Acknowledgements

## People

**Alejandro** designed and ran the experiment, captured every screenshot and
clip, and set the direction. This repository exists because he wanted the
results published even where they undermine the original conclusion.

The measurements, corrections and text were produced with AI assistance from
the "La Banda del Patio" agent team: coordination and consolidation, technical
analysis, performance verification, temporal analysis, critical review and
licence audit. The original ten-page report and the experimental design were
drafted with ChatGPT (OpenAI), and that original is preserved unmodified in
`reports/archive/`.

We state this plainly because a reader deserves to know how the work was made.
AI assistance is not a reason to distrust a measurement, and it is not a reason
to trust one either. The evidence is what counts, and the evidence is here.

## Projects studied

None of these projects is affiliated with this repository, and none of them
endorses it. Where we say something critical, it is an observation about a
build, not about the people.

| Project | Author | Licence | Relationship to this work |
|---|---|---|---|
| [`Swordpdf/ps5-mvfg`](https://github.com/Swordpdf/ps5-mvfg) | Swordpdf | GPL-3.0-or-later | Frame generation and the base payload that the FSR4 port builds on. Not redistributed here. |
| [`windystrife/ps5-mvfg-fsr4`](https://github.com/windystrife/ps5-mvfg-fsr4) | windystrife | GPL-3.0 | The FSR4-Lite research port. The build under test (`3e20749`) comes from here. Not redistributed. |
| [`HSgod/ps5-fpsunlocker-gta6`](https://github.com/HSgod/ps5-fpsunlocker-gta6) (ViceTuner) | HSgod | GPL-3.0 | FPS unlock, VRR LFC and frame generation. Relevant because its cave block overlaps the FSR4 thread blob. Not redistributed. |
| [`Lilpez/LPZ-Framegen`](https://github.com/Lilpez/LPZ-Framegen) | Lilpez (LPZ) | GPL-3.0 | The lighter-shadows/GFX_FIX patch sites and related ideas referenced by the upstream project. No code is included here. |
| [`Kemerd/Broadside-RT`](https://github.com/Kemerd/Broadside-RT) | Kemerd | GPL-3.0 | The projection filter and widen rule behind the field-of-view code referenced by the upstream project. No code is included here. |
| [`illusionyy/ps-patch-system`](https://github.com/illusionyy/ps-patch-system) | illusionyy | Apache-2.0 | The PS Patch System XML format and the padding/layout conventions the loader keeps clear of. No code is included here. |
| [`ZiZc3/VI-Patch`](https://github.com/ZiZc3/VI-Patch) | ZiZc3 | **No licence declared** | Game patches referenced in integration planning. **No code, XML or byte patch from this project is included or redistributed here.** |
| [`Eizovoid/gta-vi-ps5-patches`](https://github.com/Eizovoid/gta-vi-ps5-patches) | Eizovoid | **No licence declared** | A patch collection referenced in integration planning. **No code or XML from this project is included or redistributed here.** |
| [`amithm3/Amalgam`](https://github.com/amithm3/Amalgam) | amithm3 | GPL-3.0 | Holds a specific written permission to reuse five VI-Patch byte patches. That permission is theirs and does not extend to us. |

## Technology notices

### AMD FidelityFX Super Resolution (FSR)

AMD FidelityFX Super Resolution is a technology of Advanced Micro Devices, Inc.
The FidelityFX SDK is distributed under the MIT License. This repository does
not include the FSR4 model weights, the `v07 i8` teacher network, or any AMD
binary. "AMD", "FidelityFX" and "FSR" are trademarks or registered trademarks
of Advanced Micro Devices, Inc. This project is not affiliated with or endorsed
by AMD.

### Rockstar Games and Take-Two Interactive

Grand Theft Auto VI, Rockstar Games and related marks are trademarks or
registered trademarks of Take-Two Interactive Software, Inc. The screenshots,
crops and video frames in this repository are game imagery. They remain the
property of their respective owners and are included for research, criticism
and commentary. They are not licensed under CC BY 4.0 or MIT. No game files,
assets or full game sessions are distributed: the release holds six captured
clips of 30-37 s each. This project is not affiliated with or endorsed by
Rockstar Games or Take-Two Interactive.

### Sony Interactive Entertainment

PlayStation 5 is a trademark or registered trademark of Sony Interactive
Entertainment. This project is not affiliated with or endorsed by Sony.

### Original report

The original ten-page technical report was prepared by Alejandro with drafting
and analysis assistance from ChatGPT (OpenAI). The corrected v2 edition and the
independent audit were produced by Alejandro and the "La Banda del Patio" team.
Where the v1 and v2 differ, v2 and the audit take precedence.

## What we deliberately do not ship

Payload binaries, model weights, third-party code, third-party XML, the raw
device log, and full game sessions (the six clips are 30-37 s captures). If
you want to reproduce the measurement, you need the same public build and the
same scene; the tools here will do the arithmetic on your captures.
