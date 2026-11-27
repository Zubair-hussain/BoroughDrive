# BoroughDrive

[![Deploy demo](https://github.com/Zubair-hussain/BoroughDrive/actions/workflows/deploy-pages.yml/badge.svg)](https://github.com/Zubair-hussain/BoroughDrive/actions/workflows/deploy-pages.yml)
[![Software: MIT](https://img.shields.io/badge/software-MIT-blue)](LICENSE)
[![Dataset: CC BY 4.0](https://img.shields.io/badge/dataset-CC_BY_4.0-green)](LICENSE-DATA.md)
[![docs/](https://img.shields.io/badge/docs%2F-file_guide-orange)](docs/README.md)

**NYC fleet simulation with Tesla-inspired 3D navigation, route playback and ETA prediction.**

[Launch the HTML demo](https://zubair-hussain.github.io/BoroughDrive/) ·
[Play the walkthrough video](https://zubair-hussain.github.io/BoroughDrive/watch.html) ·
[Documentation](docs/README.md) · [GitLab setup](docs/GITLAB.md)

BoroughDrive combines citywide NYC street geometry with original synthetic
trips, GPS observations, a fitted ETA model, a Rust replay service and an
offline Three.js client. It is an independent portfolio and research project.
Tesla is a visual reference; there is no Tesla affiliation or integration.

This repository continues the **BoroughSignal** release. Existing filenames,
Python commands and notebook paths retain that name for compatibility.

**Hugging Face:** [Dataset](https://huggingface.co/datasets/zubairH123/boroughdrive-nyc-fleet-gps-eta) | [ETA model](https://huggingface.co/zubairH123/boroughdrive-nyc-eta)

## Table of contents

- [Demo video](#demo-video)
- [What is included](#what-is-included)
- [Try the sample](#try-the-sample)
- [Regenerate and test](#regenerate-and-test)
- [Build the 30 GB release](#build-the-30-gb-release)
- [Deploy on GitHub and GitLab](#deploy-on-github-and-gitlab)
- [Documentation and file descriptions](#documentation-and-file-descriptions)
- [Dataset ownership and submission](#dataset-ownership-and-submission)
- [License and attribution](#license-and-attribution)
- [Release and publication](#release-and-publication)
- [Publish and reproduce](#publish-and-reproduce)

## Demo video

[![Play the 25-second BoroughDrive walkthrough](media/BoroughSignal-Cover.png)](https://zubair-hussain.github.io/BoroughDrive/watch.html)

**[Play the video in your browser](https://zubair-hussain.github.io/BoroughDrive/watch.html)**
or [open the repository MP4](media/BoroughSignal-Explainer.mp4).
The silent 1080p video demonstrates Traffic, City and Route views. The hosted
player has playback controls and optional English descriptions. The README's
cover opens that player; it does not depend on inline video support in a
Markdown renderer.

## What is included

| Component | Included sample |
|---|---|
| NYC geometry | 136,825 normalized road parts; 8,400 visual road parts |
| Simulated routes | 180 generated routes; 25 selectable demo routes |
| Trip data | 6,000 original synthetic trips in Parquet |
| GPS-like telemetry | 240,000 observations, 40 per trip |
| ETA experiment | Portable model, baseline metrics and inference example |
| Browser demo | Three synchronized views; self-contained offline HTML |
| Replay backend | Optional Rust HTTP and event-stream service |
| Publishing | Kaggle notebook and Hugging Face dataset/model cards |

This is a simulation. It does not provide live traffic or real fleet positions.
Model results describe held-out simulated trips, not production accuracy.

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

## Deploy on GitHub and GitLab

**GitHub:** the repository is
[`Zubair-hussain/BoroughDrive`](https://github.com/Zubair-hussain/BoroughDrive).
The [Pages workflow](.github/workflows/deploy-pages.yml) publishes the HTML
demo, video player, captions and notices. Changes to website inputs on `main`
trigger deployment. See [GitHub Pages setup](docs/GITHUB-PAGES.md).

**GitLab:** the included [.gitlab-ci.yml](.gitlab-ci.yml) publishes the same
website from the default branch. Follow [GitLab setup](docs/GITLAB.md) to add
your own project remote and push this history there.

To stage the exact site locally into a new directory:

```bash
python pipeline/build_site.py --out work/site-preview
python -m http.server 8787 --directory work/site-preview
```

Open `http://127.0.0.1:8787/` for the demo or `/watch.html` for the video.
Choose an unused output directory for each build.

## Documentation and file descriptions

The **[docs/ guide](docs/README.md)** explains the architecture, every tracked
file, dataset submissions and licensing. The [file index](FILE-INDEX.tsv)
records each file's description and its latest individual Git commit.
The [directory index](DIRECTORY-INDEX.tsv) explains the folder structure.

Each file is committed separately with a descriptive subject and commit body.
To review one file's history:

```bash
git log --follow -- README.md
git log -1 --format=fuller -- pipeline/build_site.py
```

## Dataset ownership and submission

[Executed benchmark notebook](https://huggingface.co/zubairH123/boroughdrive-nyc-eta/blob/main/notebook.ipynb)
and [Run in Colab](https://huggingface.co/zubairH123/boroughdrive-nyc-eta/colab)
show measured CPU results, plots, input revisions and an explicit GPU status.
See [Hugging Face publishing and Trusted Publishers](docs/HUGGINGFACE.md).

**Copyright (c) 2026 Syed Zubair Hussain Shah.** Your original synthetic
records are licensed **CC BY 4.0**, with attribution to you. You retain
copyright while allowing reuse under that license. NYC street source data
retains its source terms.

Use [LICENSE-DATA.md](LICENSE-DATA.md) for the attribution text and exact scope.
For Kaggle, choose **CC BY 4.0** for the synthetic records. The Hugging Face
dataset card declares `cc-by-4.0`. The [publishing guide](docs/PUBLISHING.md)
explains the upload layouts. These files prepare a submission; Kaggle and
Hugging Face publication and review are separate steps.

## License and attribution

| Material | Terms |
|---|---|
| Original software and documentation | [MIT](LICENSE), copyright Syed Zubair Hussain Shah |
| Original synthetic dataset, model artifacts and media | [CC BY 4.0](LICENSE-DATA.md), same author |
| NYC street geometry | [NYC Open Data source terms](https://data.cityofnewyork.us/stories/s/Terms-of-Use/k9k7-3cje) |
| Bundled Three.js | [Upstream MIT notice](web/vendor/LICENSE) |

The full Creative Commons legal text is included in
[LICENSE-CC-BY-4.0.txt](LICENSE-CC-BY-4.0.txt). No third-party ownership or
trademark rights are claimed.

## Release and publication

- [Deploy the HTML demo with GitHub Pages](docs/GITHUB-PAGES.md)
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
