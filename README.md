# BoroughSignal

BoroughSignal is a New York City fleet-tracking portfolio demo. It includes citywide road geometry sourced from NYC Open Data, original trip and GPS simulation in all five boroughs, a fitted ETA model, a Rust replay service and an offline Three.js client.

## Try the sample

Open `BoroughSignal-Demo.html` from the release in a modern local browser. Select a borough and route, then start the replay. **Traffic** is the default and shows the active lane and nearby simulated vehicles. **City** uses the street-level chase camera with buildings. **Route** shows the full trip from overhead. The selected vehicle, next turn, remaining distance and estimated time update together across all three views. The 25-second explainer uses recorded app footage and on-screen titles. The Three.js modules and route data are embedded. Open this repository's `web/` folder through a static HTTP server for the editable browser version.

```bash
python -m http.server 8787 --directory web
```

For the Rust replay and ETA endpoints, run from the project root and open `http://127.0.0.1:8787`.

```bash
cargo test --manifest-path tracker/Cargo.toml
cargo run --release --manifest-path tracker/Cargo.toml
```

The sample delivers 136,825 normalized road parts, 8,400 visual source parts across five demo windows, 180 routes, 6,000 trips and 240,000 observations. Every borough has five selectable demo routes. The two pairs of original Parquet shards total 5,415,213 bytes. The sample model's test MAE is 14.89 s versus 28.67 s for the per-route median, on 875 held-out synthetic trips. These results reflect simulation. Chase-camera traffic, building appearances, lane layouts and signage are illustrative. The demo uses actual street centerlines and their names when available. Replay compresses trip time, and its speed selector controls playback.

## Regenerate and test

```bash
python -m pip install -r requirements.txt
python -m pipeline.generate --geometry data/geometry --out work/rebuilt --trips 6000 --per-shard 3000
python -m pipeline.train --data work/rebuilt --out work/eta
python -m pipeline.validate --data work/rebuilt --out work/validation.json
node --test tests/web.test.mjs
```

The tracked geometry is ready to use. To normalize a later release, download the official Centerline export in GeoJSON and pass it as `--snapshot`. The CLI also accepts `--download` to fetch a new snapshot directly. The city portal is updated regularly, so a later snapshot will generally produce different file hashes and routes.

```bash
python -m pipeline.roads --source nyc --snapshot ./centerline.geojson --out work/centerline
python -m pipeline.demo --geometry data/geometry --model model/eta-model.json --out web/demo-data.json
python -m pipeline.standalone --out work/BoroughSignal-Demo.html
```

## Build the 30 GB release

Run generation on attached storage with at least 35 GB free. This target refers to 30,000,000,000 compressed bytes of synthetic trip and telemetry Parquet, plus the separate geometry and release files.

```bash
python -m pipeline.generate --geometry data/geometry --out /path/to/storage/boroughsignal-30gb --target-gb 30
python -m pipeline.validate --data /path/to/storage/boroughsignal-30gb --out work/full-validation.json
```

The generator writes paired shards with SHA-256 checksums, recording the measured total. It uses bounded batches and never loads the full release into memory. The notebook's default training cap is 250,000 trip rows. Increase it after measuring available RAM and model fit time. It trains on trip summaries while retaining the telemetry table for replay and evaluation. The included sample and a smaller byte-target build were validated locally. The 30 GB profile is a reproducible target awaiting a build on larger storage.

## Release and publication

- [Release guide and verification](docs/RELEASE-GUIDE.md)
- [File inventory and individual Git commits](FILE-INDEX.tsv)
- [Directory guide commits](DIRECTORY-INDEX.tsv)
- [Portfolio case-study copy](docs/PORTFOLIO.md)

## Publish and reproduce

- [Field and source documentation](docs/DATA-DICTIONARY.md)
- [Kaggle and Hugging Face publishing workflow](docs/PUBLISHING.md)
- [Publication copy and metadata](docs/SEO.md)
- [Article](docs/ARTICLE.md)
- [Kaggle notebook](kaggle/BoroughSignal-Kaggle.ipynb)

**Built for fleet tracking, customer ETAs, and route playback prototypes.** [Work with Zubair](https://zubairhussain.xyz/).
