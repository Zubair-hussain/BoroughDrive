# BoroughDrive documentation and file guide

[Back to project](../README.md) | [Live demo](https://zubair-hussain.github.io/BoroughDrive/) | [Play video](https://zubair-hussain.github.io/BoroughDrive/watch.html)

## Contents

- [Architecture](#architecture)
- [Run and edit](#run-and-edit)
- [Data and model](#data-and-model)
- [Deploy and publish](#deploy-and-publish)
- [Ownership and licenses](#ownership-and-licenses)
- [Individual commits and release indexes](#individual-commits-and-release-indexes)
- [Every tracked file](#every-tracked-file)
- [Documentation topics](#documentation-topics)

## Architecture

BoroughDrive is the public name of the BoroughSignal project supplied in the
original ZIP. Legacy filenames are retained so notebook, pipeline and source
references continue to work. The navigation presentation is Tesla-inspired;
this project is independent and has no Tesla integration or affiliation.

The data flow is:

1. `pipeline/roads.py` normalizes NYC Open Data Centerline geometry and creates connected routes.
2. `pipeline/generate.py` generates synthetic trip summaries and GPS-like telemetry in paired Parquet shards.
3. `pipeline/train.py` fits an ETA estimator and exports portable tree parameters.
4. `pipeline/demo.py` prepares browser route data. `web/` renders Traffic, City and Route views.
5. `pipeline/standalone.py` embeds the browser assets and data into `BoroughSignal-Demo.html`.
6. `pipeline/build_site.py` stages the HTML demo, video player, captions and notices for either Pages host.

The optional Rust service in `tracker/` exposes replay and ETA endpoints.
The standalone HTML does not need that backend; its positions are simulated.
Three.js powers the 3D view and Canvas provides a fallback.

## Run and edit

Open `BoroughSignal-Demo.html` directly for the offline sample. Select a borough,
select a route and start replay. Change Traffic, City or Route to inspect the
same trip from different cameras.

For source edits, run `python -m http.server 8787 --directory web`, open
`http://127.0.0.1:8787`, and edit the HTML, CSS or JS under `web/`. Rebuild with
`python -m pipeline.standalone --out BoroughSignal-Demo.html` before publishing.
Use `node --test tests/web.test.mjs` for route and guidance checks. Browser,
notebook and Rust checks are also included; their dependencies are listed in
the source and project README.

`watch.html` plays the existing silent MP4 with native browser controls and
WebVTT descriptions. The main README's video cover opens the hosted player.
The MP4's recorded on-screen BoroughSignal branding belongs to the earlier
release; this update does not rerecord the footage.

## Data and model

The shipped sample contains 6,000 synthetic trips, 240,000 telemetry observations
and 180 routes. The browser exposes 25 selectable routes across five boroughs.
The chronological trip splits are 4,206 train, 919 validation and 875 test.
The reported model MAE of 14.89 seconds versus 28.67 seconds for the route-median
baseline is an evaluation on simulated held-out trips.

See [the data dictionary](DATA-DICTIONARY.md) for field meanings, units, joins,
source attribution and leakage considerations. Shard manifests record checksums
and row counts. The 30 GB generator profile is a reproducible target; this
repository contains the small sample. Hosted Kaggle execution, CUDA results and
production accuracy must not be inferred from the local sample results.

## Deploy and publish

- [GitHub Pages](GITHUB-PAGES.md): GitHub Actions runs the shared static-site builder and publishes the demo and video.
- [GitLab Pages](GITLAB.md): add your own GitLab project remote and push this same history; its pipeline stages the same files.
- [Dataset and model publishing](PUBLISHING.md): create separate Kaggle and Hugging Face uploads with included license notices.
- [Portfolio copy](PORTFOLIO.md) and [article](ARTICLE.md): earlier release prose you can adapt for a project presentation.

A local website preview is created by
`python pipeline/build_site.py --out work/site-preview`, followed by
`python -m http.server 8787 --directory work/site-preview`. Choose a fresh
output directory each time. Pages serves static content and does not run Rust,
training jobs or a live tracking feed.

## Ownership and licenses

Copyright (c) 2026 Syed Zubair Hussain Shah. Original software and documentation
use [MIT](../LICENSE). Original synthetic records, model artifacts and media
use [CC BY 4.0](../LICENSE-DATA.md), with the [full license](../LICENSE-CC-BY-4.0.txt)
included. The author retains ownership; downstream users receive the stated
reuse permissions and must retain applicable attribution.

NYC source geometry retains NYC Open Data terms. Bundled Three.js retains
[its upstream MIT notice](../web/vendor/LICENSE). The dataset license explains
source-derived exclusions and gives attribution text to paste into a submission.
The Hugging Face cards declare `cc-by-4.0`; Kaggle submissions should select
CC BY 4.0 for the original synthetic records. Platform acceptance remains a
separate review process.

## Individual commits and release indexes

The original bundle's history is preserved. Every changed or new file in this
publication receives its own commit with a subject and description. The
[file index](../FILE-INDEX.tsv) records the latest commit for every tracked file;
its own row uses `SELF` because embedding its own commit ID would change it.
The [directory index](../DIRECTORY-INDEX.tsv) records guide commits and counts.
Run `git log -1 --format=fuller -- PATH` or `git show COMMIT` to review a file.

The original local `BoroughSignal.git.bundle` and `assets-checksums.json` describe
the downloaded release. They are generated containers and are ignored by Git.
To package the current committed source with fresh history and checksums, run:

```bash
python -m pipeline.release --out work/BoroughSignal-Project.zip
python -m pipeline.stage_publishing --archive work/BoroughSignal-Project.zip --out work/publish
```

Use unused output paths. The release builder checks file/directory inventories
and individual commits before packaging. The staging helper copies current
license notices into separate platform uploads. Legacy article, SEO, portfolio
and original verification notes document the earlier release; consult this guide
and the current repository README for the latest name, licenses and deployment.

## Every tracked file

Paths below link directly to the source. Generated outputs and `.git/` are excluded.

| File | Explanation |
|---|---|
| [.github/DIR.md](../.github/DIR.md) | Explain GitHub automation and point to the deployment guide. |
| [.github/workflows/DIR.md](../.github/workflows/DIR.md) | Describe the Pages workflow and shared website builder. |
| [.github/workflows/deploy-pages.yml](../.github/workflows/deploy-pages.yml) | Deploy the standalone demo, video and license notices to GitHub Pages. |
| [.github/workflows/publish-huggingface.yml](../.github/workflows/publish-huggingface.yml) | Execute the benchmark notebook and publish measured outputs using restricted Hub Trusted Publishers. |
| [.gitignore](../.gitignore) | Ignore build folders, caches and generated release containers. |
| [.gitlab-ci.yml](../.gitlab-ci.yml) | Publish the same static website with GitLab Pages on the default branch. |
| [BoroughSignal-Demo.html](../BoroughSignal-Demo.html) | Self-contained BoroughDrive HTML demo with embedded data and Three.js. |
| [DIRECTORY-INDEX.tsv](../DIRECTORY-INDEX.tsv) | Lists all directories, their guide files, single-file Git commits and subtree counts. |
| [FILE-INDEX.tsv](../FILE-INDEX.tsv) | Lists every tracked file and its individual Git commit. Resolve this row with git log for FILE-INDEX.tsv. |
| [LICENSE](../LICENSE) | MIT license for original software and documentation, credited to the author. |
| [LICENSE-CC-BY-4.0.txt](../LICENSE-CC-BY-4.0.txt) | Complete official Creative Commons Attribution 4.0 legal text. |
| [LICENSE-DATA.md](../LICENSE-DATA.md) | Define CC BY 4.0 dataset ownership, attribution, scope and source exclusions. |
| [README.md](../README.md) | Introduce BoroughDrive with demo, video, contents, documentation and license links. |
| [data/DIR.md](../data/DIR.md) | Release geometry and original synthetic fleet data. |
| [data/geometry/DIR.md](../data/geometry/DIR.md) | Normalized city centerlines, demo subsets, simulator routes and source checksums. |
| [data/geometry/geometry-manifest.json](../data/geometry/geometry-manifest.json) | Road counts, source provenance and geometry checksums |
| [data/geometry/roads.geojson](../data/geometry/roads.geojson) | Citywide normalized NYC Centerline road parts with selected street metadata |
| [data/geometry/routes.json](../data/geometry/routes.json) | 180 reproducible simulated routes with joined road IDs and line geometry |
| [data/geometry/visual-roads.geojson](../data/geometry/visual-roads.geojson) | Road parts within the five demo districts used by the browser |
| [data/sample/DIR.md](../data/sample/DIR.md) | The shipped preview contains 6,000 trips and 240,000 telemetry observations. |
| [data/sample/dataset-manifest.json](../data/sample/dataset-manifest.json) | Per-shard byte sizes, descriptions, row counts and checksums |
| [data/sample/telemetry/DIR.md](../data/sample/telemetry/DIR.md) | Two Parquet files of 120,000 position observations each. |
| [data/sample/telemetry/part-00000.parquet](../data/sample/telemetry/part-00000.parquet) | Original 120,000 GPS-like events for trip shard 00000 |
| [data/sample/telemetry/part-00001.parquet](../data/sample/telemetry/part-00001.parquet) | Original 120,000 GPS-like events for trip shard 00001 |
| [data/sample/trips/DIR.md](../data/sample/trips/DIR.md) | Two Parquet files of 3,000 trip summaries each. |
| [data/sample/trips/part-00000.parquet](../data/sample/trips/part-00000.parquet) | Original synthetic trips 0 through 2,999 with model features and duration |
| [data/sample/trips/part-00001.parquet](../data/sample/trips/part-00001.parquet) | Original synthetic trips 3,000 through 5,999 with model features and duration |
| [docs/ARTICLE.md](../docs/ARTICLE.md) | BoroughSignal launch article with the updated three-view demo |
| [docs/DATA-DICTIONARY.md](../docs/DATA-DICTIONARY.md) | Define simulation fields, units, provenance, data splits and reuse terms. |
| [docs/DIR.md](../docs/DIR.md) | Field dictionary, article, verification, publishing instructions and copy for public listings. |
| [docs/GITHUB-PAGES.md](../docs/GITHUB-PAGES.md) | Explain GitHub Pages setup, video playback and deployment troubleshooting. |
| [docs/GITLAB.md](../docs/GITLAB.md) | Explain adding a GitLab remote and deploying the static site with GitLab Pages. |
| [docs/HUGGINGFACE.md](../docs/HUGGINGFACE.md) | Explain artwork, executed notebooks, benchmarking and restricted OIDC publishing to the Hub. |
| [docs/LOCAL-VERIFICATION.md](../docs/LOCAL-VERIFICATION.md) | Local verification results for the dataset, models, demo and silent video |
| [docs/PORTFOLIO.md](../docs/PORTFOLIO.md) | Ready-to-paste portfolio case study, metadata, thumbnail alt text and call to action. |
| [docs/PUBLISHING.md](../docs/PUBLISHING.md) | Prepare licensed Kaggle, Hugging Face, portfolio and website publications. |
| [docs/README.md](../docs/README.md) | Explain the architecture, workflows, licenses and every tracked file. |
| [docs/RELEASE-GUIDE.md](../docs/RELEASE-GUIDE.md) | First-read guide with package contents, verified sample metrics and Git history instructions. |
| [docs/SEO.md](../docs/SEO.md) | Discoverability copy, page titles, slugs, descriptions and platform guidance. |
| [huggingface/DIR.md](../huggingface/DIR.md) | Templates and helpers for separate dataset and model repositories. |
| [huggingface/benchmark-requirements.txt](../huggingface/benchmark-requirements.txt) | List Python dependencies for executing and publishing the benchmark notebook. |
| [huggingface/benchmark-results.png](../huggingface/benchmark-results.png) | Charts generated by the executed notebook from actual benchmark measurements. |
| [huggingface/benchmark-table.csv](../huggingface/benchmark-table.csv) | Tabular accuracy and timing measurements from the executed notebook. |
| [huggingface/benchmarks.json](../huggingface/benchmarks.json) | Measured CI benchmark results with hardware, package versions, checksums and exact input revisions. |
| [huggingface/build_benchmark.py](../huggingface/build_benchmark.py) | Generate the reproducible notebook with integrity checks, real model comparisons and charts. |
| [huggingface/dataset/DIR.md](../huggingface/dataset/DIR.md) | Metadata, Parquet configurations, loading example and source notes. |
| [huggingface/dataset/README.md](../huggingface/dataset/README.md) | Dataset card declaring CC BY 4.0 with sample loading and attribution. |
| [huggingface/model/DIR.md](../huggingface/model/DIR.md) | Model card and standard-library inference script. |
| [huggingface/model/README.md](../huggingface/model/README.md) | Model card declaring CC BY 4.0 with inference and simulation evaluation. |
| [huggingface/model/inference.py](../huggingface/model/inference.py) | Standalone CLI for running the portable ETA model |
| [huggingface/notebook.ipynb](../huggingface/notebook.ipynb) | Runnable Hub and Colab benchmark notebook, with saved outputs after the verified CI run. |
| [huggingface/prepare_hub.py](../huggingface/prepare_hub.py) | Stage original data/model, cards, thumbnail, executed notebook and measured reports for both Hub repositories. |
| [huggingface/publish_hub.py](../huggingface/publish_hub.py) | Exchange a repository-scoped OIDC credential and upload each changed Hub file in its own commit. |
| [kaggle/BoroughSignal-Kaggle.ipynb](../kaggle/BoroughSignal-Kaggle.ipynb) | Kaggle notebook for dataset verification and CPU/CUDA benchmarking |
| [kaggle/DATA-CARD.md](../kaggle/DATA-CARD.md) | Kaggle listing with sample sizes, license selection and creator credit. |
| [kaggle/DIR.md](../kaggle/DIR.md) | Reproducible notebook, notebook generator, and copy for the dataset listing. |
| [kaggle/build_notebook.py](../kaggle/build_notebook.py) | Readable source for regenerating the Kaggle notebook |
| [media/BoroughDrive-Thumbnail.png](../media/BoroughDrive-Thumbnail.png) | User-supplied promotional thumbnail, preserved unchanged from tesla-thumbnail.png. |
| [media/BoroughSignal-Cover.png](../media/BoroughSignal-Cover.png) | Cover extracted from the updated Traffic view product film |
| [media/BoroughSignal-Explainer.mp4](../media/BoroughSignal-Explainer.mp4) | Silent 25-second 1080p walkthrough of the Traffic, City and Route views |
| [media/BoroughSignal-Explainer.srt](../media/BoroughSignal-Explainer.srt) | Timed English descriptions for the silent product film |
| [media/BoroughSignal-Explainer.vtt](../media/BoroughSignal-Explainer.vtt) | English descriptive captions for the hosted walkthrough video. |
| [media/DIR.md](../media/DIR.md) | The 25-second silent 1080p replay video, descriptive captions and cover. |
| [media/render.py](../media/render.py) | Generate the 1080p silent product film and captions from captured app footage |
| [model/DIR.md](../model/DIR.md) | Portable decision trees, test metrics and an exported parity fixture. |
| [model/eta-model.json](../model/eta-model.json) | Fitted portable gradient-boosted ETA model parameters |
| [model/metrics.json](../model/metrics.json) | Reproducible baseline and held-out model evaluation |
| [model/parity-fixture.json](../model/parity-fixture.json) | 32 test vectors and expected portable model predictions |
| [pipeline/DIR.md](../pipeline/DIR.md) | Python tooling for geometry, simulation, training, validation, demo builds and publishing. |
| [pipeline/build_site.py](../pipeline/build_site.py) | Stage only the demo, video, captions and notices for static hosting. |
| [pipeline/demo.py](../pipeline/demo.py) | Prepare routable geometry and outgoing street names for the browser |
| [pipeline/generate.py](../pipeline/generate.py) | Seeded fleet trip and telemetry generator with sharded byte-target mode |
| [pipeline/release.py](../pipeline/release.py) | Build the ZIP and verify individual Git commits, directory guides and SHA-256 contents. |
| [pipeline/roads.py](../pipeline/roads.py) | Fetch or normalize NYC streets and sample connected route paths |
| [pipeline/stage_publishing.py](../pipeline/stage_publishing.py) | Stage platform-specific uploads with licenses and attribution included. |
| [pipeline/standalone.py](../pipeline/standalone.py) | Embed browser assets and replay data into portable UTF-8 HTML. |
| [pipeline/train.py](../pipeline/train.py) | Fit and export ETA models and measure chronological test error |
| [pipeline/validate.py](../pipeline/validate.py) | Check geometry, all sample shards, joins and model parity |
| [requirements.txt](../requirements.txt) | Python environment dependencies for data generation and model training |
| [tests/DIR.md](../tests/DIR.md) | Browser, notebook, route and tracker tests. |
| [tests/browser.py](../tests/browser.py) | Browser tests and frame captures for the three replay views |
| [tests/notebook.py](../tests/notebook.py) | Run the Kaggle notebook code cells locally in order |
| [tests/tracker_http.py](../tests/tracker_http.py) | HTTP model parity and concurrent SSE position latency checks for Rust |
| [tests/web.test.mjs](../tests/web.test.mjs) | Check route interpolation, mapped street names and turn direction |
| [tracker/Cargo.toml](../tracker/Cargo.toml) | Rust crate metadata and Axum/Tokio dependency declarations |
| [tracker/DIR.md](../tracker/DIR.md) | Rust crate and the server implementation. |
| [tracker/src/DIR.md](../tracker/src/DIR.md) | API, replay timing, HTTP events, portable model inference and embedded tests. |
| [tracker/src/main.rs](../tracker/src/main.rs) | Rust ETA endpoint, distance-based replay, SSE and model parity tests |
| [watch.html](../watch.html) | Responsive video player with playback controls, captions and source attribution. |
| [web/DIR.md](../web/DIR.md) | Dashboard, trip state, replay geometry, camera modes and pinned viewer dependencies. |
| [web/app.js](../web/app.js) | Coordinate the three camera choices and synchronized replay HUD |
| [web/demo-data.json](../web/demo-data.json) | Browser-ready road network, named segments and 25 selectable routes |
| [web/index.html](../web/index.html) | Editable BoroughDrive dashboard entry point with three navigation views. |
| [web/package.json](../web/package.json) | Pinned Three.js version and package commands |
| [web/scene.js](../web/scene.js) | Route interpolation, turn detection, minimap and Canvas camera fallback |
| [web/style.css](../web/style.css) | Responsive navigation dashboard with light Traffic view styling |
| [web/three-view.js](../web/three-view.js) | Three.js roadway visualization, fleet traffic, and City and Route cameras |
| [web/vendor.mjs](../web/vendor.mjs) | Copy pinned Three.js build assets from npm to the served folder |
| [web/vendor/DIR.md](../web/vendor/DIR.md) | Pinned Three.js modules and the upstream MIT license. |
| [web/vendor/LICENSE](../web/vendor/LICENSE) | Upstream MIT license for vendored Three.js modules |
| [web/vendor/three.core.min.js](../web/vendor/three.core.min.js) | Unmodified pinned Three.js r180 core runtime from npm |
| [web/vendor/three.module.min.js](../web/vendor/three.module.min.js) | Unmodified pinned Three.js r180 rendering runtime from npm |

## Documentation topics

- [Hugging Face notebooks, thumbnail and Trusted Publishers](HUGGINGFACE.md)

- [Field dictionary and source provenance](DATA-DICTIONARY.md)
- [Original local verification measurements](LOCAL-VERIFICATION.md)
- [Release introduction](RELEASE-GUIDE.md)
- [GitHub deployment and video explanation](GITHUB-PAGES.md)
- [GitLab setup and deployment](GITLAB.md)
- [Dataset/platform publishing](PUBLISHING.md)
- [Portfolio case study](PORTFOLIO.md)
- [Search and listing copy](SEO.md)
- [Launch article](ARTICLE.md)

The root README includes a `docs/` badge for this guide. Repository topics include
`documentation`, `fleet-tracking`, `synthetic-data`, `github-pages` and `gitlab-pages`.
