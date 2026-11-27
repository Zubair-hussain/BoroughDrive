"""Generate a standalone Hub/Colab notebook; execute it to obtain real outputs."""
import argparse
import json
from pathlib import Path
from textwrap import dedent


def build(output):
    cells = []

    def cell(kind, source):
        item = {"cell_type": kind, "id": f"benchmark-{len(cells):02d}",
                "metadata": {}, "source": dedent(source).strip() + "\n"}
        if kind == "code":
            item.update(execution_count=None, outputs=[])
        cells.append(item)

    cell("markdown", """
    # BoroughDrive: executed fleet ETA benchmarks

    ![BoroughDrive promotional artwork](https://huggingface.co/datasets/zubairH123/boroughdrive-nyc-fleet-gps-eta/resolve/main/assets/tesla-thumbnail.png)

    Original synthetic data by **Syed Zubair Hussain Shah**, licensed CC BY 4.0.
    This notebook measures a chronological holdout of simulated trips, not real-world driving accuracy.
    The supplied thumbnail is promotional artwork from the earlier BoroughSignal branding, not a screenshot.

    [Dataset](https://huggingface.co/datasets/zubairH123/boroughdrive-nyc-fleet-gps-eta) |
    [Model](https://huggingface.co/zubairH123/boroughdrive-nyc-eta) |
    [Live demo](https://zubair-hussain.github.io/BoroughDrive/) |
    [Source](https://github.com/Zubair-hussain/BoroughDrive)

    **Run all cells** in Python 3.11 or newer. The published copy includes outputs from
    an actual GitHub Actions CPU run. It is not a continuously running notebook server.
    The Hub's Open in Colab button launches your own interactive session.
    No Hugging Face token is required to read these public inputs.
    """)
    cell("code", """
    import importlib.util, subprocess, sys
    assert sys.version_info >= (3, 11), "Use Python 3.11+ (the CI run uses Python 3.12)."
    required = {"numpy":"numpy>=1.26,<3", "pandas":"pandas>=2.2,<3",
                "pyarrow":"pyarrow>=17,<24", "sklearn":"scikit-learn==1.8.0",
                "xgboost":"xgboost>=2.1,<4", "matplotlib":"matplotlib>=3.9,<4",
                "huggingface_hub":"huggingface_hub>=1.19,<3"}
    missing = [spec for name, spec in required.items() if importlib.util.find_spec(name) is None]
    if importlib.util.find_spec("sklearn"):
        from importlib.metadata import version
        if version("scikit-learn") != "1.8.0": missing.append("scikit-learn==1.8.0")
    if missing:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "--quiet", *missing])
    print("Benchmark dependencies are available.")
    """)
    cell("markdown", """
    ## 1. Record the environment and pin the input revisions

    Hardware, library versions, source revisions and thread limits are recorded with
    every run. Timing values are specific to this machine and workload.
    """)
    cell("code", """
    import hashlib, json, os, platform, shutil, time
    from datetime import datetime, timezone
    from importlib.metadata import version
    from pathlib import Path
    import numpy as np
    import pandas as pd
    import pyarrow.parquet as pq
    import matplotlib.pyplot as plt
    from IPython.display import display
    from huggingface_hub import HfApi, snapshot_download
    from sklearn.ensemble import HistGradientBoostingRegressor
    from threadpoolctl import threadpool_limits

    OUTPUT = Path("benchmark-output")
    OUTPUT.mkdir(exist_ok=True)
    DATASET = "zubairH123/boroughdrive-nyc-fleet-gps-eta"
    MODEL = "zubairH123/boroughdrive-nyc-eta"
    THREADS = 4
    api = HfApi(token=False)
    dataset_revision = api.repo_info(DATASET, repo_type="dataset").sha
    model_revision = api.repo_info(MODEL, repo_type="model").sha
    data_root = Path(snapshot_download(DATASET, repo_type="dataset", revision=dataset_revision,
                                     allow_patterns=["data/**"], token=False)) / "data"
    model_root = Path(snapshot_download(MODEL, repo_type="model", revision=model_revision,
                                      allow_patterns=["eta-model.json", "parity-fixture.json"], token=False))
    nvidia = shutil.which("nvidia-smi")
    gpu_probe = subprocess.run([nvidia, "--query-gpu=name,memory.total", "--format=csv,noheader"],
                               capture_output=True, text=True) if nvidia else None
    gpu_visible = bool(gpu_probe and gpu_probe.returncode == 0 and gpu_probe.stdout.strip())
    environment = {
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "python": sys.version, "platform": platform.platform(),
        "processor": platform.processor(), "logical_cpus": os.cpu_count(), "threads": THREADS,
        "libraries": {name: version(name) for name in ["numpy", "pandas", "pyarrow", "scikit-learn", "xgboost", "matplotlib", "huggingface_hub"]},
        "dataset_revision": dataset_revision, "model_revision": model_revision,
        "github_run_url": ("https://github.com/" + os.environ["GITHUB_REPOSITORY"] + "/actions/runs/" + os.environ["GITHUB_RUN_ID"]) if os.environ.get("GITHUB_RUN_ID") else None,
        "github_source_commit": os.environ.get("GITHUB_SHA"),
        "gpu_hardware": gpu_probe.stdout.strip().splitlines() if gpu_visible else [],
    }
    print(json.dumps(environment, indent=2))
    """)
    cell("markdown", """
    ## 2. Verify all sample shards and the chronological split

    Checksums, row counts, trip-to-telemetry joins and all 40 observation sequence
    indices are checked before fitting. Only predeparture features enter the models.
    """)
    cell("code", """
    manifest = json.loads((data_root / "dataset-manifest.json").read_text())
    for entry in manifest["files"]:
        path = data_root / entry["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == entry["sha256"], entry["path"]
        assert pq.ParquetFile(path).metadata.num_rows == entry["rows"]
    trips = pd.concat([pd.read_parquet(path) for path in sorted((data_root / "trips").glob("*.parquet"))], ignore_index=True)
    telemetry = pd.concat([pd.read_parquet(path) for path in sorted((data_root / "telemetry").glob("*.parquet"))], ignore_index=True)
    assert len(trips) == manifest["trips"] == 6000
    assert len(telemetry) == manifest["events"] == 240000
    assert trips.trip_id.is_unique
    assert telemetry.trip_id.isin(trips.trip_id).all()
    assert not telemetry.duplicated(["trip_id", "sequence"]).any()
    grouped = telemetry.groupby("trip_id").sequence.agg(["min", "max", "count"])
    assert len(grouped) == len(trips)
    assert (grouped["count"] == 40).all() and (grouped["min"] == 0).all() and (grouped["max"] == 39).all()
    FEATURES = ["distance_m", "segment_count", "departure_hour", "day_of_week", "weather_code", "congestion_index", "borough_code"]
    assert np.isfinite(trips[FEATURES + ["duration_s"]].to_numpy()).all()
    train = trips[trips.split == "train"].copy()
    validation = trips[trips.split == "validation"].copy()
    test = trips[trips.split == "test"].copy()
    assert train.departure_utc.max() < validation.departure_utc.min()
    assert validation.departure_utc.max() < test.departure_utc.min()
    assert {"train":len(train), "validation":len(validation), "test":len(test)} == manifest["split_counts"]
    print(f"Verified {len(trips):,} synthetic trips, {len(telemetry):,} observations and {trips.route_id.nunique()} observed route IDs.")
    display(trips.groupby("split", sort=False).agg(trips=("trip_id", "size"), mean_duration_s=("duration_s", "mean")))
    display(trips.head())
    """)
    cell("markdown", """
    ## 3. Fit CPU models and evaluate the published portable model

    The baseline uses route medians computed from training trips only. The reference
    model uses the original fixed hyperparameters and seed. The portable model is
    evaluated independently from its published JSON. XGBoost CPU uses the same test rows.
    The validation split is displayed for inspection; no tuning is performed on test data.

    Training and prediction timing exclude data download. Prediction timing is the
    median of five warmed batches of 875 rows. The stored portable model was already
    trained, so its training time is unavailable rather than zero.
    """)
    cell("code", """
    def metrics(y, prediction):
        error = np.abs(np.asarray(y) - np.asarray(prediction))
        return {"mae_s":float(error.mean()), "rmse_s":float(np.sqrt(np.mean(error**2))),
                "p90_abs_error_s":float(np.percentile(error, 90))}

    def timed_predict(function):
        function()
        times = []
        for _ in range(5):
            start = time.perf_counter()
            prediction = function()
            times.append((time.perf_counter() - start)*1000)
        return np.asarray(prediction), float(np.median(times))

    results, predictions = [], {}
    route_medians = train.groupby("route_id").duration_s.median()
    with threadpool_limits(limits=THREADS):
        pred, latency = timed_predict(lambda: test.route_id.map(route_medians).fillna(train.duration_s.median()).to_numpy())
        predictions["Route median"] = pred
        results.append({"model":"Route median", "train_s":None, "predict_batch_ms":latency, **metrics(test.duration_s, pred)})
        start = time.perf_counter()
        reference = HistGradientBoostingRegressor(max_iter=120, max_leaf_nodes=23, early_stopping=False,
            l2_regularization=.2, random_state=721).fit(train[FEATURES], train.duration_s)
        fit_s = time.perf_counter()-start
        pred, latency = timed_predict(lambda: reference.predict(test[FEATURES]))
        predictions["Reference CPU"] = pred
        results.append({"model":"Reference CPU", "train_s":fit_s, "predict_batch_ms":latency, **metrics(test.duration_s, pred)})

    portable = json.loads((model_root / "eta-model.json").read_text())
    assert portable["features"] == FEATURES and portable["comparison"] == "lte"
    def portable_predict(row):
        total = portable["base"]
        for tree in portable["trees"]:
            node = tree[0]
            while not node[5]: node = tree[node[2] if row[node[0]] <= node[1] else node[3]]
            total += node[4]
        return total
    fixtures = json.loads((model_root / "parity-fixture.json").read_text())
    parity_delta = max(abs(portable_predict(item["features"])-item["expected_s"]) for item in fixtures)
    assert parity_delta < .005
    test_rows = test[FEATURES].to_numpy().tolist()
    pred, latency = timed_predict(lambda: [portable_predict(row) for row in test_rows])
    predictions["Published portable JSON"] = pred
    results.append({"model":"Published portable JSON", "train_s":None, "predict_batch_ms":latency, **metrics(test.duration_s, pred)})

    import xgboost as xgb
    xgb_parameters = dict(n_estimators=120, max_depth=5, learning_rate=.08, base_score=float(train.duration_s.mean()),
                          tree_method="hist", n_jobs=THREADS, random_state=721)
    with threadpool_limits(limits=THREADS):
        start = time.perf_counter()
        booster = xgb.XGBRegressor(device="cpu", **xgb_parameters).fit(train[FEATURES], train.duration_s)
        fit_s = time.perf_counter()-start
        pred, latency = timed_predict(lambda: booster.predict(test[FEATURES]))
    predictions["XGBoost CPU"] = pred
    results.append({"model":"XGBoost CPU", "train_s":fit_s, "predict_batch_ms":latency, **metrics(test.duration_s, pred)})
    table = pd.DataFrame(results).set_index("model")
    display(table.round(4))
    print(f"Portable-model fixture parity: {parity_delta:.8f} s maximum difference across {len(fixtures)} fixtures.")
    """)
    cell("markdown", """
    ## 4. Optional CUDA benchmark

    This runs only with a visible NVIDIA GPU. The fitted booster must report a CUDA
    device; a silent CPU fallback is a failed check, not a GPU result. GitHub's standard
    runner is CPU-only. Select a GPU in Colab or Kaggle to run this section yourself.
    """)
    cell("code", """
    gpu_result = {"status":"skipped", "reason":"No visible NVIDIA GPU on this runner."}
    if gpu_visible:
        start = time.perf_counter()
        cuda_model = xgb.XGBRegressor(device="cuda", **xgb_parameters).fit(train[FEATURES], train.duration_s)
        fit_s = time.perf_counter()-start
        actual_device = json.loads(cuda_model.get_booster().save_config())["learner"]["generic_param"]["device"]
        assert actual_device.startswith("cuda"), actual_device
        pred, latency = timed_predict(lambda: cuda_model.predict(test[FEATURES]))
        gpu_result = {"status":"passed", "device":actual_device, "train_s":fit_s,
                      "predict_batch_ms":latency, **metrics(test.duration_s, pred)}
        predictions["XGBoost CUDA"] = pred
        results.append({"model":"XGBoost CUDA", **{key:value for key,value in gpu_result.items() if key not in ["status", "device"]}})
        table = pd.DataFrame(results).set_index("model")
    print(json.dumps(gpu_result, indent=2))
    """)
    cell("markdown", """
    ## 5. Inspect accuracy, errors and timing

    Lower error is better. The same later 875 synthetic trips are used in every row.
    Inference bars describe the implementations in this notebook, not a production
    service latency guarantee. No production or real-traffic claims are made.
    """)
    cell("code", """
    plt.style.use("seaborn-v0_8-whitegrid")
    figure, axes = plt.subplots(2, 2, figsize=(13, 9), layout="constrained")
    colors = ["#8092a0", "#177d73", "#235dab", "#8052a3", "#cd8c22"][:len(table)]
    axes[0,0].barh(table.index, table.mae_s, color=colors)
    axes[0,0].set(xlabel="Mean absolute error (seconds)", title="Same chronological test split")
    for name, values in predictions.items():
        axes[0,1].hist(np.abs(test.duration_s.to_numpy()-values), bins=35, histtype="step", label=name)
    axes[0,1].set(xlabel="Absolute error (seconds)", ylabel="Trips", title="Error distribution")
    axes[0,1].legend(fontsize=8)
    actual = test.duration_s.to_numpy()
    axes[1,0].scatter(actual, predictions["Published portable JSON"], s=9, alpha=.45, color="#235dab")
    bounds = [0, max(actual.max(), predictions["Published portable JSON"].max())]
    axes[1,0].plot(bounds, bounds, "--", color="#555")
    axes[1,0].set(xlabel="Simulated duration (seconds)", ylabel="Predicted duration (seconds)", title="Published model predictions")
    axes[1,1].barh(table.index, table.predict_batch_ms, color=colors)
    axes[1,1].set(xlabel=f"Median warm batch time (ms / {len(test)} trips)", title="Measured inference on this runner")
    figure.suptitle("BoroughDrive | synthetic fleet ETA benchmark", fontsize=17)
    figure.savefig(OUTPUT/"benchmark-results.png", dpi=150)
    from IPython.display import Image
    display(Image(filename=str(OUTPUT/"benchmark-results.png")))
    plt.close(figure)
    """)
    cell("markdown", """
    ## 6. Save the report and provenance

    The JSON includes exact Hub revisions, dataset checksums, hardware, library
    versions, model errors, timings, run link and GPU status. Trusted Publishers
    authenticates the CI upload; it is not an endorsement or an independent review
    of these measurements. The report does not replace evaluation on real fleet data.
    """)
    cell("code", """
    baseline_mae = results[0]["mae_s"]
    portable_mae = next(row["mae_s"] for row in results if row["model"] == "Published portable JSON")
    report = {
        "status":"passed", "synthetic":True, "environment":environment,
        "dataset":{"repo_id":DATASET, "revision":dataset_revision, "trips":len(trips), "telemetry":len(telemetry),
                   "manifest_sha256":hashlib.sha256((data_root/"dataset-manifest.json").read_bytes()).hexdigest(),
                   "split_counts":manifest["split_counts"], "verified_shards":len(manifest["files"])},
        "model":{"repo_id":MODEL, "revision":model_revision,
                 "artifact_sha256":hashlib.sha256((model_root/"eta-model.json").read_bytes()).hexdigest()},
        "benchmarks":results, "gpu":gpu_result, "portable_parity_max_delta_s":parity_delta,
        "portable_mae_improvement_percent":100*(baseline_mae-portable_mae)/baseline_mae,
        "timing_protocol":"Training excludes downloads. Prediction is median of 5 warmed batches of 875 trips; 4 CPU threads.",
    }
    (OUTPUT/"benchmarks.json").write_text(json.dumps(report, indent=2, allow_nan=False), encoding="utf-8")
    table.to_csv(OUTPUT/"benchmark-table.csv")
    print(f"Published portable model: {portable_mae:.4f} s MAE; baseline: {baseline_mae:.4f} s MAE.")
    print(f"MAE reduction on this synthetic holdout: {report['portable_mae_improvement_percent']:.2f}%.")
    print("Saved benchmark-output/benchmarks.json, benchmark-table.csv and benchmark-results.png.")
    """)
    notebook = {"cells":cells, "metadata":{"kernelspec":{"display_name":"Python 3", "language":"python", "name":"python3"},
                "language_info":{"name":"python", "version":"3.12"}}, "nbformat":4, "nbformat_minor":5}
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(notebook, indent=1)+"\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(__file__).with_name("notebook.ipynb"))
    build(parser.parse_args().out)
