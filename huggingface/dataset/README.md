---
license: cc-by-4.0
tags:
  - synthetic
  - geospatial
  - gps
  - new-york-city
  - fleet-tracking
  - eta-prediction
  - parquet
  - transportation
  - time-series
language:
  - en
configs:
  - config_name: trips
    default: true
    data_files:
      - split: sample
        path: data/trips/*.parquet
  - config_name: telemetry
    data_files:
      - split: sample
        path: data/telemetry/*.parquet
---
# BoroughDrive — NYC Synthetic Fleet GPS and ETA Dataset

![BoroughDrive promotional artwork](assets/tesla-thumbnail.png)

*Supplied promotional artwork with earlier BoroughSignal branding; not a screenshot of the current demo.*

[Dataset](https://huggingface.co/datasets/zubairH123/boroughdrive-nyc-fleet-gps-eta) | [ETA model](https://huggingface.co/zubairH123/boroughdrive-nyc-eta) | [Live demo](https://zubair-hussain.github.io/BoroughDrive/) | [Video](https://zubair-hussain.github.io/BoroughDrive/watch.html)


**Original synthetic fleet records on New York City roads.** The preview has 6,000 trips, 240,000 GPS-like observations, and 180 generated paths across five boroughs. Citywide GeoJSON contains 136,825 normalized centerline parts from NYC Open Data. The browser prototype renders five neighborhoods in Three.js and can play back routes through a Rust service.

- **Trips** contains the model features and duration label. The config is exposed as `sample`. Filter its `split` column for the chronological train (4,206), validation (919), and test (875) groups.
- **Telemetry** contains 40 timestamped GPS-like observations per trip. Join it on `trip_id`.
- **Geometry** contains GIS-ready street lines and the simulator route catalog.
- **Dataset manifest** gives a description, row count, byte count and SHA-256 for each shard.
- **Data dictionary** explains units, source, split dates, routing assumptions and reuse terms.

```python
from datasets import load_dataset
trips = load_dataset("zubairH123/boroughdrive-nyc-fleet-gps-eta", "trips", split="sample", streaming=True)
print(next(iter(trips)))
```

Suggested use cases include fleet replay, data ingestion QA, ETA model experiments, and evaluating how applications handle noisy GPS. Positions, congestion and trip durations are simulated. [NYC Open Data Centerline](https://data.cityofnewyork.us/d/inkn-q76z) supplies the street shapes.

**Publisher:** Syed Zubair Hussain Shah. [Work with Zubair](https://zubairhussain.xyz/).

**License:** Copyright (c) 2026 Syed Zubair Hussain Shah. Original synthetic
records are CC BY 4.0. See `LICENSE-DATA.md` and `LICENSE-CC-BY-4.0.txt` in this
dataset release for scope and attribution. NYC source geometry retains its
source terms. [Project and provenance](https://github.com/Zubair-hussain/BoroughDrive).

## Executed benchmarks and runnable notebook

[View the executed notebook](notebook.ipynb) | [Run in Colab](https://huggingface.co/zubairH123/boroughdrive-nyc-eta/colab) | [Measured JSON report](benchmarks.json) | [CSV table](benchmark-table.csv)

![Measured benchmark results](benchmark-results.png)

The notebook verifies all four Parquet shards, checks trip/telemetry joins and
chronological splits, compares the route-median baseline with fresh CPU fits
and the published portable model, and displays accuracy, error and timing charts.
Saved outputs come from an actual GitHub Actions run. Input revisions, hardware,
package versions and the timing protocol are recorded in the JSON report.
CPU-only runs explicitly skip CUDA. These are synthetic-data results and do
not establish real fleet accuracy or GPU speedups. The Hub renders saved outputs;
use Colab to start your own live session.

[![Run benchmarks](https://github.com/Zubair-hussain/BoroughDrive/actions/workflows/publish-huggingface.yml/badge.svg)](https://github.com/Zubair-hussain/BoroughDrive/actions/workflows/publish-huggingface.yml)

## Trusted Publishers

This repository accepts benchmark publications from the BoroughDrive GitHub
Actions workflow using repository-scoped, short-lived OIDC credentials.
The publisher is restricted to `Zubair-hussain/BoroughDrive`, `main`, and
`.github/workflows/publish-huggingface.yml`. This setting authenticates uploads;
it is not an endorsement or independent benchmark certification.
[Setup and reproduction instructions](PUBLISHING.md).
