# BoroughSignal release guide

BoroughSignal is a reproducible fleet simulation and offline 3D demo. It combines official NYC street centerlines with simulated trips, synthetic GPS observations, and an experimental ETA model.

## Read the ZIP in this order

1. Open `BoroughSignal-Demo.html`, then choose **Start replay**. **Traffic**, **City** and **Route** share the same trip state. No server is required for offline replay.
2. Read `README.md` for build commands and the 30 GB generation recipe. The shipping dataset is the small sample.
3. Use `FILE-INDEX.tsv` for each file's purpose and Git reference. `DIRECTORY-INDEX.tsv` describes every directory and gives a real single-file Git commit for its guide.
4. Open `docs/PUBLISHING.md` and stage assets for Kaggle, Hugging Face and your portfolio. `docs/SEO.md` and `docs/PORTFOLIO.md` contain ready-to-paste text.
5. Open `docs/LOCAL-VERIFICATION.md` for measured results and outstanding hosted checks.

## What is in the sample

| Artifact | Contents |
|---|---|
| Geometry | 136,825 normalized road parts and 8,400 demo-area road parts |
| Routes | 180 generated routes. The offline demo includes 25 selectable routes across five boroughs. |
| Trip rows | 6,000 total, split chronologically into 4,206 training, 919 validation, and 875 test |
| Telemetry | 240,000 observations, with 40 observations per trip |
| Parquet | Four original shards totaling 5,415,213 bytes |
| Reference CPU ETA model | 14.89 s mean absolute error against 28.67 s for the per-route median on the same held-out simulation |
| SaaS walkthrough | 25 seconds, 1920 × 1080, H.264, silent, with optional descriptive captions |

The 30 GB build command is included. The size above describes the shipped Parquet sample. The hosted Kaggle run, CUDA evaluation and production fleet accuracy remain unverified.

## Verify the commit history

```bash
git clone BoroughSignal.git.bundle BoroughSignal-source
git -C BoroughSignal-source show --stat <commit-from-index>
git -C BoroughSignal-source log -1 --format=%H -- FILE-INDEX.tsv
```

Git records files. Each directory is represented by its individually committed `DIR.md`, with the root represented by `README.md`. The file index points to one single-file commit for each tracked file. Its own commit is resolved through the final command above, since embedding its own hash would change the file and create a different commit.

The ZIP builder emits `BoroughSignal.git.bundle` and `assets-checksums.json` during packaging. The bundle carries the committed history. The manifest records SHA-256 digests for the tracked files and bundle. Those two generated containers are described here and are outside the bundled commit history.
