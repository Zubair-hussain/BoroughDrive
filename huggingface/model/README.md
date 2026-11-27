---
license: cc-by-4.0
pipeline_tag: tabular-regression
datasets:
  - zubairH123/boroughdrive-nyc-fleet-gps-eta
metrics:
  - mae
  - rmse
tags:
  - eta-prediction
  - fleet-tracking
  - synthetic-data
  - new-york-city
  - rust
  - scikit-learn
  - gradient-boosting
---
# BoroughDrive — NYC Fleet ETA Regression

![BoroughDrive promotional artwork](assets/tesla-thumbnail.png)

*Supplied promotional artwork with earlier BoroughSignal branding; not a screenshot of the current demo.*

[Dataset](https://huggingface.co/datasets/zubairH123/boroughdrive-nyc-fleet-gps-eta) | [ETA model](https://huggingface.co/zubairH123/boroughdrive-nyc-eta) | [Live demo](https://zubair-hussain.github.io/BoroughDrive/) | [Video](https://zubair-hussain.github.io/BoroughDrive/watch.html)


The trained gradient-boosted tree model predicts elapsed trip seconds from seven predeparture features. The model was trained with scikit-learn. The portable JSON artifact includes split thresholds, leaves, feature order and intercept. It is designed for BoroughSignal's Rust tracker and can be evaluated with the included Python inference function.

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

**License:** Copyright (c) 2026 Syed Zubair Hussain Shah. The original model
artifact is CC BY 4.0; `inference.py` uses the included MIT software license.
See `LICENSE-DATA.md` for scope and the included full Creative Commons text.
[Source repository](https://github.com/Zubair-hussain/BoroughDrive).

## Executed benchmarks and runnable notebook

[View the executed notebook](notebook.ipynb) | [Run in Colab](https://huggingface.co/zubairH123/boroughdrive-nyc-eta/colab) | [Measured JSON report](benchmarks.json) | [CSV table](benchmark-table.csv)

![Measured benchmark results](benchmark-results.png)

The notebook verifies the sample shards and temporal split, then compares a
route-median baseline, fresh CPU models and the published portable JSON model.
Saved outputs include measured MAE, RMSE, P90 error, training and prediction
times, charts, exact input revisions, hardware and package versions. The
optional CUDA section is skipped on CPU-only runners. These are synthetic-data
results, not production accuracy or GPU speedup claims. The Hub renders saved
outputs; use Colab to start an interactive session.

[![Run benchmarks](https://github.com/Zubair-hussain/BoroughDrive/actions/workflows/publish-huggingface.yml/badge.svg)](https://github.com/Zubair-hussain/BoroughDrive/actions/workflows/publish-huggingface.yml)

## Trusted Publishers

This repository accepts benchmark publications from the BoroughDrive GitHub
Actions workflow using repository-scoped, short-lived OIDC credentials.
The publisher is restricted to `Zubair-hussain/BoroughDrive`, `main`, and
`.github/workflows/publish-huggingface.yml`. This setting authenticates uploads;
it is not an endorsement or independent benchmark certification.
[Setup and reproduction instructions](PUBLISHING.md).
