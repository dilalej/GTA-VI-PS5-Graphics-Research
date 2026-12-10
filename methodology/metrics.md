# Methodology: what each metric means, and what it does not

Three metrics appear in this repository. They answer different questions and none of them is a quality score.

## High-frequency energy ratio (HF)

```
HF = SD(Y - G0.7(Y)) / SD(Y - G2(Y))
```

`Y` is luma, `G` is a Gaussian blur with the given sigma in pixels.

- **Increases with:** local detail, but also noise, aliasing, compression artefacts and stronger local contrast.
- **Does not increase with:** a genuinely sharper edge, necessarily. Edge width is the measurement for that.
- **Used for:** the 16-region urban comparison and the exploratory forest set.
- **Reported as:** a median of paired ratios, within one image pair, with a bootstrap CI over regions.

A note on what the CI does and does not mean: it describes stability across the 16 regions of one pair. Sixteen regions agreeing says the scene is not driven by a single patch. It says nothing about whether a second session would repeat it.

## Laplacian standard deviation

Secondary high-frequency indicator, `SD` of a Laplacian-filtered luma crop. It responded more strongly than the HF ratio (+42.97% for SOLIZ 4K against TAA 4K), and it is more sensitive to aliasing and codec noise. We report it as a cross-check, not as a second confirmation, because the two are not independent.

## Temporal residual

```
residual = RMS(patch difference) / pooled RMS(high-pass energy)
```

Over 24x24 patches around tracked background features, after motion compensation, on 8-bit PQ luma.

- **Increases with:** position change, width change, contrast change, cadence change and compression.
- **Is not:** an aliasing measurement, a ghosting measurement, or proof of instability.
- **Noise floor:** duplicate-frame pairs give a median of 0.0000 and a p90 of 0.036-0.061. Values well above that are signal, but the signal is mixed.
- **Calibration:** none. This is not photometry.

## Subpixel edge measurement

`tools/edge_temporal.py` fits an edge profile and reports position, 10-90% transition width, frame-to-frame jitter and double-edge structure.

Validation with 300 synthetic cases per test:

| Test | Result |
|---|---|
| Edge position | 0.010 px MAE |
| Jitter | 0.009 px MAE |
| Double edge, 60/40 split at 2 px | detected |
| Ghost, 30% at 2 px | **not resolved** |

That last line bounds every claim in the temporal report: it can measure jitter and edge jumps, and it cannot detect a subtle ghost.

## Why we publish the failures

The v1 report contained an edge-width table with no generator. It is withdrawn here. The scripts that failed a validation (the 30% ghost test) are published with that result, not quietly dropped, because a reader needs the sensitivity limit to judge the numbers.
