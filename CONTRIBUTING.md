# Contributing

This is a small research repository, not a mod. The most useful contributions are corrections and new measurements.

## Corrections

If a number is wrong, say which file, which line, which value, and what it should be, with the source (a script output, a hash, a log line). Corrections are applied as a new version of the report, and the old version stays in `reports/archive/`. We do not silently edit published numbers.

If a claim is overstated, that is also a correction. The labels **Measured**, **Estimate** and **Hypothesis** exist so this can be argued about precisely.

## New measurements

Please include:

- the build and hash you used;
- the exact settings, including whether SKIP, jitter and frame generation were on;
- the scene and the camera path, so someone can repeat it;
- the raw files, or their hashes if they are too large;
- what you expected before you measured, if you are willing. It makes the result easier to trust.

## What we will not take

- Payload binaries, model weights or third-party patch code. They belong in their own repositories under their own licences.
- Measurements with no scene description, no build and no settings.
- "Mode X looks sharper" without a method. That is exactly the claim this repository had to withdraw.

## Tone

The projects studied are maintained by people doing difficult work for free. Criticise a build, never a person, and bring the log line.
