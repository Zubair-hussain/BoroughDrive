# NYC Synthetic Fleet GPS and ETA Dataset

**Project:** [BoroughDrive](https://github.com/Zubair-hussain/BoroughDrive).
**License selection:** CC BY 4.0 for the original synthetic dataset.
Copyright (c) 2026 Syed Zubair Hussain Shah; ownership remains with the author.
Include `LICENSE-DATA.md` and the full license text with your submission.
NYC street geometry retains its source terms; the software uses MIT.

BoroughSignal provides **6,000 simulated trips**, **240,000 timestamped GPS observations**, and **180 generated routes** across all five New York City boroughs. Trips and telemetry are available in Parquet. The included project archive contains the city street geometry, a reproducible simulator, a baseline and trained ETA model, and a 3D replay demo.

**Subtitle:** NYC fleet simulation with GPS traces, chronological splits and ETA targets.

| File | Rows | Contents |
|---|---:|---|
| `trips-00000.parquet` | 3,000 | Trip features and target duration in seconds |
| `trips-00001.parquet` | 3,000 | Trip features and target duration in seconds |
| `telemetry-00000.parquet` | 120,000 | Position and speed observations for trip shard 00000 |
| `telemetry-00001.parquet` | 120,000 | Position and speed observations for trip shard 00001 |

Join trips to telemetry using `trip_id`. Within each trip, order observations using `sequence`. The chronological `split` column in the trip table identifies 4,206 training, 919 validation and 875 test trips. Use only the seven pre-departure variables listed in the data dictionary for ETA prediction. Telemetry observed during a trip can reveal the target.

**Start here.** Attach this dataset to `BoroughSignal-Kaggle.ipynb`, run its CPU cells, then view the route-median comparison and the local verification report. The notebook can attempt an optional CUDA run when a compatible GPU and XGBoost environment are available.

**What it supports.** GPS pipeline tests, fleet replay, map prototypes, and regression baselines. Trip times, weather and congestion are simulated. Street shapes come from public New York City Centerline data. On the held-out simulated trips, the shipped model achieved a 14.89-second mean absolute error against 28.67 seconds for the per-route median. These are simulation results.

**Suggested search terms.** Fleet tracking, geospatial, synthetic GPS, delivery ETA prediction, regression, New York City. Select relevant tags available in Kaggle's picker.

**Author:** Syed Zubair Hussain Shah. [Portfolio](https://zubairhussain.xyz/) · [NYC Open Data Centerline](https://data.cityofnewyork.us/d/inkn-q76z) · [NYC Open Data terms](https://data.cityofnewyork.us/stories/s/Terms-of-Use/k9k7-3cje)
