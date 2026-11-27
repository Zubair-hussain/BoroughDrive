# Local verification

| Check | Result |
|---|---|
| Official source coverage | 122,331 City Centerline records normalized into 136,825 line parts |
| Full geometry and Parquet sample | Validated hashes, road and route IDs, schemas, chronological partitions, all 6,000 trip rows and all 240,000 event rows |
| Compressed-byte target mode | Tested an 8,000,000-byte target. Generated and validated 8,062,270 bytes in three shard pairs. |
| Reference ETA | 14.8854 s holdout MAE, 28.6737 s route-median MAE, 875 test rows |
| XGBoost CPU | 14.8115 s holdout MAE on the same 875 simulated trips, 0.000112 s maximum portable-export difference across 32 probes |
| Browser tests | Chromium software WebGL rendered actual Three.js. Desktop and mobile controls, the traffic, street-level and overhead cameras, named turn guidance, ETA countdown, reduced motion, Canvas fallback and offline HTML completed browser replay. |
| MP4 | 25-second 1920×1080 H.264 product film with no audio track. Browser footage shows all three views. A separate SRT file describes the shots. |
| 30 GB build | Generation profile included. Full-scale output awaits a volume with sufficient room. |
| Rust binary and external runs | Cargo compilation, Rust HTTP benchmark, Kaggle CUDA execution and external publication await an appropriate runtime and signed-in platform access. |

The sample results apply to generated records. Running Cargo and the HTTP test is required before publishing a Rust latency claim.

```bash
cargo test --manifest-path tracker/Cargo.toml
cargo run --release --manifest-path tracker/Cargo.toml
# In a second terminal
python tests/tracker_http.py --out work/tracker-benchmark.json
```

The Python test suite needs the project dependencies. The browser test additionally uses Playwright and Chromium. Set `BOROUGHSIGNAL_CHROMIUM` to a Chromium executable if needed. The explainer is built with FFmpeg, Pillow and Liberation Sans.
