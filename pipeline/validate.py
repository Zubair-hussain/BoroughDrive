"""Validate road provenance, every telemetry shard, and portable ETA fixtures."""
import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np
import pandas as pd
from pipeline.generate import EVENT_COLUMNS, FEATURES, TRIP_COLUMNS
from pipeline.roads import DISTRICTS, ORIGIN, digest, write_json
from pipeline.train import infer


def frame(path, storage):
    return pd.read_parquet(path) if storage == "parquet" else pd.read_csv(path)


def run(root, data, report):
    root, data = Path(root), Path(data)
    geo = root / "data/geometry"
    geometry = json.loads((geo / "geometry-manifest.json").read_text())
    manifest = json.loads((data / "dataset-manifest.json").read_text())
    for name, expected in geometry["files"].items():
        assert digest(geo / name) == expected, name
    assert geometry["files"]["routes.json"] == manifest["routes_sha256"]
    routes = json.loads((geo / "routes.json").read_text())
    roads = json.loads((geo / "roads.geojson").read_text())["features"]
    road_ids = {road["id"] for road in roads}
    assert len(road_ids) == len(roads) == geometry["roads"]
    assert len(routes) == geometry["routes"]
    for i, route in enumerate(routes):
        assert route["route_id"] == i and route["distance_m"] >= 400
        assert all(road in road_ids for road in route["road_ids"])
    split_counts = Counter()
    borough_counts = Counter()
    next_trip = total_events = total_bytes = 0
    pairs = {}
    for entry in manifest["files"]:
        path = data / entry["path"]
        assert digest(path) == entry["sha256"], entry["path"]
        assert path.stat().st_size == entry["bytes"], entry["path"]
        total_bytes += entry["bytes"]
        pairs.setdefault(path.name, {})[path.parent.name] = (path, entry["rows"])
    for name in sorted(pairs):
        trip_file, trip_rows = pairs[name]["trips"]
        event_file, event_rows = pairs[name]["telemetry"]
        trips = frame(trip_file, manifest["format"])
        events = frame(event_file, manifest["format"])
        point_count = manifest["samples_per_trip"]
        assert len(trips) == trip_rows and len(events) == event_rows == trip_rows * point_count
        assert tuple(trips.columns) == TRIP_COLUMNS and tuple(events.columns) == EVENT_COLUMNS
        assert not trips.isna().any().any() and not events.isna().any().any()
        assert np.array_equal(trips.trip_id, np.arange(next_trip, next_trip + trip_rows))
        assert np.array_equal(events.trip_id, np.repeat(trips.trip_id, point_count))
        assert np.array_equal(events.sequence, np.tile(np.arange(point_count), trip_rows))
        assert np.all(events.offset_s.to_numpy().reshape(-1, point_count)[:, -1] == trips.duration_s)
        assert (np.diff(events.offset_s.to_numpy().reshape(-1, point_count), axis=1) >= 0).all()
        assert trips.route_id.between(0, len(routes)-1).all()
        assert trips.duration_s.gt(0).all() and trips.congestion_index.between(0,1).all()
        assert events.longitude.between(-74.3,-73.65).all() and events.latitude.between(40.45,41.0).all()
        assert events.accuracy_m.gt(0).all() and events.speed_mps.ge(0).all()
        days = ((trips.departure_utc - int(ORIGIN.timestamp())) // 86400).to_numpy()
        expected_splits = np.where(days < 42, "train", np.where(days < 51, "validation", "test"))
        assert np.array_equal(trips.split, expected_splits)
        split_counts.update(trips.split)
        borough_counts.update(trips.borough_code)
        next_trip += trip_rows
        total_events += event_rows
    assert manifest["data_bytes"] == total_bytes and total_bytes >= manifest["target_bytes"]
    assert manifest["trips"] == next_trip and manifest["events"] == total_events
    assert manifest["split_counts"] == split_counts
    assert manifest["borough_counts"] == {borough: borough_counts[i] for i, borough in enumerate(DISTRICTS)}
    model = json.loads((root / "model/eta-model.json").read_text())
    probes = json.loads((root / "model/parity-fixture.json").read_text())
    assert len(probes) == 32 and tuple(model["features"]) == FEATURES
    assert all(abs(infer(model, probe["features"])-probe["expected_s"]) < .005 for probe in probes)
    result = {"status": "passed", "road_parts": len(roads), "routes": len(routes),
              "trips": next_trip, "events": total_events, "bytes": total_bytes,
              "shards": len(pairs), "portable_predictions": len(probes), "data_source": geometry["geometry"]}
    write_json(report, result, 2)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--data", type=Path, default=Path("data/sample"))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.root, args.data, args.out), indent=2))
