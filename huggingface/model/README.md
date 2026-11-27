---
license: other
license_name: publisher-specified
library_name: sklearn
pipeline_tag: tabular-regression
tags:
  - eta-prediction
  - fleet-tracking
  - synthetic-data
  - new-york-city
  - rust
---
# BoroughSignal — NYC Fleet ETA

The trained gradient-boosted tree model predicts elapsed trip seconds from seven predeparture features. The portable JSON artifact includes split thresholds, leaves, feature order and intercept. It loads directly in BoroughSignal's Rust tracker and can be evaluated with the Python inference function.

| Temporally held-out simulation | MAE | RMSE | P90 absolute error |
|---|---:|---:|---:|
| Per-route historical median | 28.67 s | 40.05 s | 62.00 s |
| BoroughSignal | 14.89 s | 21.08 s | 32.03 s |

The released model trained on 4,206 trips and evaluated on 875 test trips. The synthetic target is related by design to distance, weather and congestion. It measures prediction within the simulator, and a fleet deployment would need real trip labels and a separate evaluation.

- `eta-model.json` contains portable tree parameters.
- `metrics.json` records the dataset manifest checksum and scores.
- `parity-fixture.json` supplies 32 expected outputs for another implementation.
- `inference.py` is a standalone inference example for this artifact.

```bash
python inference.py --model eta-model.json 1320 12 17 3 0 0.30 0
```

Input order is distance in meters, number of road parts, departure hour in NYC local time, day of week with Monday = 0, weather code, congestion from 0 to 1, borough code.

**Publisher:** Syed Zubair Hussain Shah. [Work with Zubair](https://zubairhussain.xyz/).
