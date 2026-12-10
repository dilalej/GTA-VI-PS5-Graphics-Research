# Combining frame generation with other patch sets

**Status:** analysis of published source. **No combination has been run on a console by us.** Last checked 10 December 2026 against `Swordpdf/ps5-mvfg` `13e23e1`, `windystrife/ps5-mvfg-fsr4` `6072cb8` and `ZiZc3/VI-Patch` `64766a7`.

This page exists because the same 11 KB of eboot padding is shared by at least four projects, and the game has no loader to arbitrate between them. Every address below is quoted from the project that owns it, with `file:line`, so it can be re-checked instead of trusted.

## The space everyone shares

The eboot keeps a text padding between its last code byte and `.rodata`, and patches write executable code there:

| Boundary | Address | Source |
|---|---|---|
| Padding start | `0x8F69300` | `native/one/cave_layout.h:20` (last code byte at `0x8F692DB`) |
| Padding end (`.rodata`) | `0x8F6C000` | `native/one/cave_layout.h:21` |
| Total | 11,520 B | difference of the two above |

## Who writes where

Frame generation (`ps5-mvfg-fsr4`, the same layout as `ps5-mvfg`):

| Piece | Usual address | Size | Source |
|---|---|---|---|
| Register hook blob | `0x8F6A000` | 3,877 B | `native/one/ps5fg.c:56` states `0x8F6A000 + 3877`; code at `native/m2r/m2inj.c:34` |
| Two world-wait stubs | `0x8F6AF80`, `0x8F6AFA0` | small | `native/one/cave_layout.h:4` |
| Module loader (thread blob) | `0x8F6B000` | 2,068 B | address `native/one/ps5fg.c:58`, size `native/m3b2/threadblob_blob.h:3` |

VI-Patch (`src/caves.map:45-52`):

| Piece | Range | Size |
|---|---|---|
| Freecam | `0x8F6B000-0x8F6B3B1` | 945 B |
| Custom radio | `0x8F6B700-0x8F6B744`, `0x8F6B780-0x8F6B880` | 68 B + 256 B |
| Unlock hidden settings | `0x8F6B880-0x8F6B992` | 274 B |
| Gyro aim | `0x8F6BC00-0x8F6BDD0` | 458 B used, 464 B range |
| 120 Hz | `0x8F6BE00-0x8F6BEF0` | 240 B |
| No Bloom | `0x8F6BF00-0x8F6BF5A` | 90 B |
| FOV | `0x8F6BFA8-0x8F6BFF8` | 80 B |

ViceTuner v1.32, as recorded by VI-Patch itself (`src/caves.map:55`): a 5,176 B block at `0x8F6ABC0-0x8F6BFF8`, chosen at game start as the topmost clean stretch of the padding.

## What follows from the addresses

- **The frame generation thread blob and VI-Patch Freecam start on the same byte** (`0x8F6B000`). With fixed addresses they cannot both be active; whichever writes second either fails its zero check or overwrites the first.
- **ViceTuner's 5,176 B block covers the thread blob and most VI-Patch pieces.** This is exclusivity, not ordering: no load sequence makes them fit.
- **The register hook blob (3,877 B) and the thread blob (2,068 B) are separate, large requests.** Free space measured in total bytes is not enough; each needs one contiguous stretch. A full VI-Patch set leaves no 3,877 B gap. A minimal subset does, but only while ViceTuner is not also reserving its 560 B: with both, the largest remaining gap is 2,937 B and the hook is refused.
- **Since `cave_layout.h` v0.6 (1 December 2026) the loader moves each piece to the first free stretch**, keeps a known-mod table and refuses when nothing fits. Builds before v0.6 write at fixed addresses and only check that the bytes are zero, so a cave that another payload touched after that check is a crash during play, not at load. The build this study measured, `3e20749`, already has v0.6; `553c5ea` adds that only the PS Patch System lines switched on at this launch are kept clear, with a retry. That failure mode is what [`experimental-patches/001-cave-keep-clear-vicetuner.patch`](../experimental-patches/001-cave-keep-clear-vicetuner.patch) reserves room for.

## What the placer does with each combination

Ran on the host with the project's own placer logic (`cave_layout.h`, margins and 64-byte alignment included) and the published ranges. **Not a console test.**

| Combination | Register hook, 3,877 B | Thread blob, 2,068 B | Result |
|---|---|---|---|
| Clean game | `0x8F6A000` | `0x8F6B000` | Fits |
| Clean + ViceTuner, 560 B | `0x8F6A000` | `0x8F69300` | Fits |
| Minimal VI-Patch, 2,749 B | `0x8F6AD40` | `0x8F6A040` | Fits |
| Minimal VI-Patch + ViceTuner, hook as one 3,877 B piece | No 3,877 B gap (largest is 2,937 B) | Would fit | **Refused** |
| Minimal VI-Patch + ViceTuner, hook split 2,692 + 677 B | `0x8F6A040` and `0x8F6B000` | `0x8F6B680` | **Fits** |
| Full VI-Patch, with or without ViceTuner | No gap | No gap | **Refused** |

ViceTuner with frame generation off reserves 560 B of eboot hooks (`src/offsets.h:3-15`); its larger block is a fallback that prefers private module tails. That is why the second row fits and the fifth does not.

### The hook can be split

The register hook is not a single indivisible block. Rebuilding it from source with the project's flags gives 3,877 B in two symbols: `reg_entry` (2,692 B at offset 0), 508 B of alignment padding, and `hook2` (677 B at offset `0xC80`). The rebuild is byte-identical to the checked-in blob (SHA-256 `550932d6…e7760`), the object has no relocations, and the disassembly has no RIP-relative operand. `hook2` is reached through an address the loader publishes, not through a fixed jump.

So two 2,700 B pieces replace one 3,877 B request, and the combination fits without new calls, jumps or executable pages. [`experimental-patches/005-split-reghook.patch`](../experimental-patches/005-split-reghook.patch) writes the two pieces behind a marker, and both pieces are watched until the game's first registration call. It compiles and passes the host tests; it has not run on a console.

## What we have not tested

- No combination of frame generation, VI-Patch and ViceTuner has been run on a console by us. These are address conflicts, not observed crashes.
- Only 01.002.001 offsets are published. Other game builds and firmware can differ, and a payload with a wrong offset can corrupt unrelated code.
- The fork's known-mod table covers the VI-Patch pieces listed above, not every patch system in circulation.
- The 5,176 B ViceTuner block is quoted from VI-Patch's measurement, not re-measured here.

Corrections are welcome: an address cited with `file:line` is easy to check, and we would rather fix this page than defend it.
