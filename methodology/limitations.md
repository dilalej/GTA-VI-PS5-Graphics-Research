# Limitations

Everything here is true of this dataset and unflattering on purpose.

## 1. One session, one scene, one pair

Static results rest on a single image pair per resolution. Motion results rest on one clip per mode. There is no replication, so "the effect repeats" is untested by construction.

## 2. Labels are testimony

`VIDEO-MANIFEST.json` records `"mode not yet verified in video"`. Which screenshot or clip belongs to which mode comes from the tester's notes and the chronological filename order. Nothing in the image proves it. If two labels are swapped, the headline static number changes sign (+15.50% becomes about -13.4%).

## 3. TAA was active under FSR4

The payload log shows TAA RUN in 667/667 windows, 0 skipped dispatches. The comparison is TAA+FSR4 against TAA. SKIP was never run, so its image quality is unknown and its cost saving is arithmetic, not a measurement of a working mode.

## 4. The 1440p images carry the system scaler

"Output 1440P" is a 1440p output scaled 1.5x by the system to 4K when the JPEG is saved. Rows comparing 4K with 1440p mix resolution, output path and scaler.

## 5. The videos cannot show 4K detail

Clips are 1920x1088, from a 4K output downscaled about 2x and a 1440p output about 1.33x. Edges of 1-2 px at 4K are not representable. Any claim about 4K aliasing from these clips is out of reach.

## 6. Cadence confounds the 4K temporal numbers

The 4K neural clips run at 33 and 29 sampled FPS against 40 for TAA 4K. Residual correlates with FPS at r = -0.886 across modes. At matched cadence (1440p) the residual is +8.4% for SOLIZ and -6.0% for full FSR4. The +19.3% and +29.2% figures are exploratory because of this.

## 7. The 40 FPS readings are censored

`40 LOCK` at 39.96 means any mode reading 40 is clamped. It tells you the mode fits under the cap in that scene, not how much room it has. Continuous telemetry medians are lower than HUD medians for the same clip.

## 8. Insertion is not every frame

Twenty-nine percent of logged blocks fall below 80% insertion. A captured frame may therefore be TAA only. Without per-frame insertion data, we cannot say for certain which frames carried the upscaler.

## 9. The edge measurement has a sensitivity floor

`validate_edge_metric.py` resolves position and jitter to about 0.01 px and detects a 60/40 double edge at 2 px, but not a 30% ghost at 2 px. Subtle ghosting is outside what we can report.

## 10. Statistics are descriptive

Confidence intervals are bootstrapped over regions of one image pair. They are not a test of reproducibility. Dependence between frames within a clip rules out treating 250,630 patch pairs as 250,630 independent samples.

## 11. No causal claim about the implementation

We name three candidates for the shimmer seen in fast 4K pans (jitter sign with both axes flipped, 63 history resets in 410 windows, no reactive mask in the inputs) and we prove the double accumulation of TAA+FSR4 does **not** happen, because FSR4 overwrites the TAA output. None of that identifies a defect or a responsible line of code.

## 12. This is not a review of the project

We do not know why TAA runs under FSR4 in this build. It may be intentional, a default, or a bug fixed later. `553c5ea` adds a guard for a memory conflict with another mod; it does not change the TAA state. We make no claim about intent, quality or acceptance by the maintainers.
