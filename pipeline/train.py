"""Train a portable trip-duration model and benchmark it against route medians."""
import argparse
import json
from pathlib import Path
import time

import numpy as np
import pandas as pd
from pipeline.generate import FEATURES, TARGET
from pipeline.roads import digest, write_json


def read_trips(path, max_rows):
    if max_rows < 100:
        raise ValueError("Use at least 100 trips across the temporal splits")
    manifest = json.loads((path / "dataset-manifest.json").read_text())
    files = [path / file["path"] for file in manifest["files"] if file["path"].startswith("trips/")]
    frames = []
    remaining = max_rows
    for file in files:
        if manifest["format"] == "parquet":
            from pyarrow.parquet import ParquetFile
            batches = ParquetFile(file).iter_batches(batch_size=min(25_000, remaining))
            for batch in batches:
                chunk = batch.slice(0, remaining)
                frames.append(chunk.to_pandas())
                remaining -= len(chunk)
                if not remaining:
                    break
        else:
            frame = pd.read_csv(file, nrows=remaining)
            frames.append(frame)
            remaining -= len(frame)
        if not remaining:
            break
    return pd.concat(frames, ignore_index=True), manifest


def evaluate(y, estimate):
    error = np.abs(y - estimate)
    return {"mae_s": round(float(error.mean()), 4), "rmse_s": round(float(np.sqrt(np.mean(error ** 2))), 4),
            "p90_abs_error_s": round(float(np.percentile(error, 90)), 4)}


def sklearn_tree(nodes):
    return [[int(n["feature_idx"]), float(n["num_threshold"]), int(n["left"]), int(n["right"]),
             float(n["value"]), bool(n["is_leaf"]), bool(n["missing_go_to_left"])] for n in nodes]


def xgb_tree(node):
    result = []
    def pack(item):
        index = len(result)
        result.append(None)
        if "leaf" in item:
            result[index] = [0, 0, 0, 0, item["leaf"], True, False]
        else:
            children = {child["nodeid"]: child for child in item["children"]}
            left = pack(children[item["yes"]])
            right = pack(children[item["no"]])
            result[index] = [FEATURES.index(item["split"]), item["split_condition"], left, right, 0,
                             False, item["yes"] == item["missing"]]
        return index
    pack(node)
    return result


def infer(model, row):
    amount = model["base"]
    for tree in model["trees"]:
        node = tree[0]
        while not node[5]:
            value = row[node[0]]
            if np.isnan(value):
                goes_left = node[6]
            elif model["comparison"] == "lt":
                goes_left = np.float32(value) < np.float32(node[1])
            else:
                goes_left = value <= node[1]
            node = tree[node[2] if goes_left else node[3]]
        amount += node[4]
    return amount


def run(data, output, engine="sklearn", max_rows=250_000, threads=4):
    from threadpoolctl import threadpool_limits
    data, output = Path(data), Path(output)
    output.mkdir(parents=True, exist_ok=True)
    frame, manifest = read_trips(data, max_rows)
    train = frame[frame.split == "train"]
    validation = frame[frame.split == "validation"]
    test = frame[frame.split == "test"]
    if min(len(train), len(validation), len(test)) == 0:
        raise ValueError("All three chronological splits must contain rows")
    assert train.departure_utc.max() < validation.departure_utc.min() < test.departure_utc.min()
    baseline_lookup = train.groupby("route_id")[TARGET].median()
    x, y = train[list(FEATURES)], train[TARGET]
    start = time.perf_counter()
    with threadpool_limits(limits=threads):
        if engine == "sklearn":
            import sklearn
            from sklearn.ensemble import HistGradientBoostingRegressor
            estimator = HistGradientBoostingRegressor(max_iter=120, max_leaf_nodes=23, early_stopping=False,
                                                      l2_regularization=.2, random_state=721).fit(x, y)
            model = {"base": float(estimator._baseline_prediction[0, 0]), "comparison": "lte",
                     "trees": [sklearn_tree(tree[0].nodes) for tree in estimator._predictors]}
            library = {"scikit-learn": sklearn.__version__}
        else:
            import xgboost as xgb
            device = engine.split("-", 1)[1]
            # Set the intercept explicitly so the exported Rust model has the same base.
            estimator = xgb.XGBRegressor(n_estimators=120, max_depth=5, learning_rate=.08,
                                         base_score=float(y.mean()), tree_method="hist", device=device,
                                         n_jobs=threads, random_state=721)
            estimator.fit(x, y)
            if device == "cuda":
                config = json.loads(estimator.get_booster().save_config())
                active = config["learner"]["generic_param"]["device"]
                if not active.startswith("cuda"):
                    raise RuntimeError(f"CUDA was requested but the fitted booster reports {active}")
            model = {"base": float(estimator.get_params()["base_score"]),
                     "comparison": "lt",
                     "trees": [xgb_tree(json.loads(line)) for line in estimator.get_booster().get_dump(dump_format="json")]}
            estimator.save_model(output / "native-model.json")
            library = {"xgboost": xgb.__version__}
        wall = time.perf_counter() - start
        scores = {}
        for name, split in (("validation", validation), ("test", test)):
            baseline = split.route_id.map(baseline_lookup).fillna(y.median()).to_numpy()
            features = split[list(FEATURES)]
            predictions = estimator.predict(features)
            scores[name] = {"rows": len(split), "route_median": evaluate(split[TARGET].to_numpy(), baseline),
                            "model": evaluate(split[TARGET].to_numpy(), predictions)}
    model.update({"features": list(FEATURES), "target": "duration_s", "engine": engine,
                  "trained_on": "synthetic", "schema_version": 1})
    probes = test[list(FEATURES)].iloc[:32]
    expected = estimator.predict(probes)
    actual = [infer(model, row) for row in probes.to_numpy()]
    delta = float(np.max(np.abs(expected - actual)))
    if delta > .005:
        raise ValueError(f"Portable model parity failed: {delta:.5f}s")
    write_json(output / "eta-model.json", model)
    write_json(output / "parity-fixture.json", [{"features": row, "expected_s": value}
               for row, value in zip(probes.to_numpy().tolist(), actual)])
    metrics = {"engine": engine, "library": library, "wall_s_including_export": round(wall, 4),
               "train_rows": len(train), "rows_loaded": len(frame), "data_source": manifest["source"],
               "synthetic": True, "data_manifest_sha256": digest(data / "dataset-manifest.json"),
               "portable_parity_max_delta_s": delta, **scores}
    write_json(output / "metrics.json", metrics, 2)
    return metrics


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--data", type=Path, required=True)
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--engine", choices=("sklearn", "xgb-cpu", "xgb-cuda"), default="sklearn")
    cli.add_argument("--max-rows", type=int, default=250_000)
    cli.add_argument("--threads", type=int, default=4)
    args = cli.parse_args()
    print(json.dumps(run(args.data, args.out, args.engine, args.max_rows, args.threads), indent=2))
