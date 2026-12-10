# Reports

| Report | Scope |
|---|---|
| [`FSR4_BASE_PS5_TECHNICAL_REPORT_v2.pdf`](FSR4_BASE_PS5_TECHNICAL_REPORT_v2.pdf) | The corrected edition. Eleven pages: executive summary, test design, forest test, urban static comparison, per-region table, visual crops, performance, temporal stability, motion method, conclusions, and a full list of corrections. |
| [`archive/FSR4_BASE_PS5_TECHNICAL_REPORT_v1.pdf`](archive/FSR4_BASE_PS5_TECHNICAL_REPORT_v1.pdf) | The original, unmodified. Kept so the corrections can be audited rather than trusted. |
| [`01-static-comparison.md`](01-static-comparison.md) | The urban comparison in text: metric definition, 16 regions, paired ratios, the withdrawn edge table, robustness checks. |
| [`02-temporal-stability.md`](02-temporal-stability.md) | Edge behaviour in motion: method, synthetic validation, fast-pan result, and the cadence confound. |
| [`03-performance-budget.md`](03-performance-budget.md) | Where a frame goes: output chains, measured block costs, frame budget, why the 4K numbers are GPU-bound. |

## How to read the labels

**Measured** - reproduced by at least two people, or read directly from code, a log or a hash.
**Estimate** - arithmetic on measured values, with the margin stated.
**Hypothesis** - plausible, with some indication, no proof yet.

No hypothesis in this repository becomes a conclusion without a new measurement. Where a number is reported without its noise floor or sample count, that is a defect; tell us and we will fix it.
