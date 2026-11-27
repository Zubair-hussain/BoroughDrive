# Hugging Face artwork, notebooks and Trusted Publishers

## Public repositories

- [Dataset](https://huggingface.co/datasets/zubairH123/boroughdrive-nyc-fleet-gps-eta)
- [ETA model](https://huggingface.co/zubairH123/boroughdrive-nyc-eta)
- [Executed notebook](https://huggingface.co/zubairH123/boroughdrive-nyc-eta/blob/main/notebook.ipynb)
- [Open the notebook in Colab](https://huggingface.co/zubairH123/boroughdrive-nyc-eta/colab)
- [Benchmark workflow and run history](https://github.com/Zubair-hussain/BoroughDrive/actions/workflows/publish-huggingface.yml)

## Thumbnail

The supplied `tesla-thumbnail.png` is preserved as
`media/BoroughDrive-Thumbnail.png` in GitHub and `assets/tesla-thumbnail.png`
in each Hub repository. Both cards display it with a caption identifying it as
promotional artwork. It carries the earlier BoroughSignal name. It is not a
capture of the current demo, and no Tesla affiliation is claimed.

## Running the notebook

The Hub renders `notebook.ipynb` with saved code outputs, tables and charts.
Use **Open in Colab** to run a fresh interactive session. The Hub notebook page
is a document with executed results, not a permanently running Jupyter server.
The notebook runs on Python 3.11+ and needs no login to read its public inputs.

The notebook downloads the four Parquet sample shards, pins the dataset and
model revisions, verifies checksums and joins, and reports the chronological
split. It measures a route-median baseline, a freshly fitted scikit-learn CPU
model, the published portable JSON model and XGBoost CPU. An optional CUDA
section runs only with a visible NVIDIA GPU and verifies the fitted device.
The standard GitHub runner is CPU-only, so it records the GPU section as skipped.

Charts compare MAE, error distributions, predicted versus actual simulated
duration, and median warmed inference time. Reports include Python and library
versions, hardware information, input checksums, source commit and workflow URL.
All accuracy figures describe synthetic held-out trips, not production traffic.
Training excludes downloads; prediction uses five warmed batches of 875 trips.
No timing result is presented as a general hardware or production guarantee.

## Trusted Publishers

Hugging Face Trusted Publishers authenticates CI uploads using short-lived OIDC
credentials. It is a publishing configuration, not a verified-author badge,
endorsement, benchmark certification or independent evaluation.

Both Hub repositories have a GitHub Actions publisher restricted to:

| Claim | Required value |
|---|---|
| Issuer | `https://token.actions.githubusercontent.com` |
| `repository` | `Zubair-hussain/BoroughDrive` |
| `ref` | `refs/heads/main` |
| `workflow_ref` | `Zubair-hussain/BoroughDrive/.github/workflows/publish-huggingface.yml@refs/heads/main` |

Each publish step sets `HF_OIDC_RESOURCE` to its exact destination. The job has
`id-token: write` and `contents: read`. No long-lived `HF_TOKEN` is stored as a
GitHub secret. The helper captures the short-lived credential without logging
it and uploads each changed file in its own descriptive commit.

To review or revoke a publisher, open **Settings > Trusted Publishers** in
the corresponding dataset or model repository. Changing the branch, repository
name or workflow path requires updating these claims before publishing again.

## Reproduce or rerun

In GitHub, open **Actions > Run benchmarks and publish to Hugging Face > Run workflow**.
Website and benchmark deployments have separate workflows. Benchmark source,
card, thumbnail, data, model and license changes on `main` also trigger a run.
The run artifact contains the executed notebook, JSON report, chart and CSV table.
The Hub is updated only after all notebook cells complete successfully.

To execute locally in a Python 3.11+ environment:

```bash
python -m pip install -r huggingface/benchmark-requirements.txt
python huggingface/build_benchmark.py --out work/benchmark/notebook.ipynb
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=600 work/benchmark/notebook.ipynb
```

The notebook writes `benchmark-output/` beside the notebook. Freshly generated
source has no outputs; running it produces measured outputs. The checked-in
notebook and report are snapshots of the first successful CI run. Later Hub
results carry their own run time and revisions and may differ in timings.

References: [Hugging Face Trusted Publishers](https://huggingface.co/docs/hub/trusted-publishers),
[Hub notebook rendering and Colab](https://huggingface.co/docs/hub/notebooks).
