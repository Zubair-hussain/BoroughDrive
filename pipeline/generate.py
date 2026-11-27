"""Generate reproducible NYC fleet trips and GPS-like telemetry from a route catalog."""
import argparse
from collections import Counter
import csv
import gzip
import io
import json
from pathlib import Path
import shutil

import numpy as np
from pipeline.roads import DISTRICTS, ORIGIN, digest, segment_m, write_json

FEATURES = ("distance_m", "segment_count", "departure_hour", "day_of_week",
            "weather_code", "congestion_index", "borough_code")
TARGET = "duration_s"
TRIP_COLUMNS = ("trip_id", "route_id", "departure_utc", "split", *FEATURES, TARGET)
EVENT_COLUMNS = ("trip_id", "sequence", "offset_s", "longitude", "latitude", "speed_mps", "heading_deg",
                 "accuracy_m", "reported_altitude_m", "dropped_signal")
SPLITS = {"train": (0, 42), "validation": (42, 51), "test": (51, 60)}
WEATHER = ("dry", "rain", "snow")
POINTS = 40


def trip_batch(rng, routes, start, count):
    indices = rng.integers(len(routes), size=count)
    day = rng.integers(0, 60, size=count)
    hour = rng.integers(0, 24, size=count)
    seconds = rng.integers(0, 3600, size=count)
    # Hours here are UTC and the fixed UTC-5 offset applies to the January-February scenario.
    local_hour = (hour - 5) % 24
    weekday = (day + ORIGIN.weekday() - (hour < 5)) % 7
    weather = rng.choice(3, size=count, p=(.82, .14, .04))
    rush = np.isin(local_hour, [7, 8, 9, 16, 17, 18]) * (weekday < 5)
    distance = np.array([routes[i]["distance_m"] for i in indices])
    segments = np.array([len(routes[i]["road_ids"]) for i in indices])
    borough = np.array([list(DISTRICTS).index(routes[i]["borough"]) for i in indices])
    congestion = np.round(np.clip(rng.beta(2, 4, size=count) + rush * .32 + (borough == 0) * .10, 0, 1), 4)
    noise = rng.lognormal(0, .11, size=count)
    duration = np.maximum(1, np.rint((distance / (11 - congestion * 6.5 - weather * .8)
                                      + segments * (2.3 + congestion * 2.7)) * noise)).astype(np.int32)
    split = np.where(day < 42, "train", np.where(day < 51, "validation", "test"))
    return dict(zip(TRIP_COLUMNS, (np.arange(start, start + count), indices, int(ORIGIN.timestamp()) +
                    day * 86400 + hour * 3600 + seconds, split, distance, segments, local_hour, weekday,
                    weather, congestion, borough, duration)))


def points_for(route):
    coordinates = np.array(route["coordinates"])
    cumulative = np.r_[0, np.cumsum([segment_m(a, b) for a, b in zip(coordinates, coordinates[1:])])]
    along = np.linspace(0, cumulative[-1], POINTS)
    return np.stack([np.interp(along, cumulative, coordinates[:, dimension]) for dimension in range(2)], axis=-1)


def event_batch(rng, trips, all_points):
    total = len(trips["trip_id"])
    path = all_points[trips["route_id"]]
    distance = trips["distance_m"]
    duration = trips[TARGET]
    # Log-normal random error and signal gaps are independent of the model's ETA label.
    accuracy = rng.lognormal(1.1, .31, size=(total, POINTS))
    noise = rng.normal(size=path.shape) * accuracy[:, :, None] * np.array([1 / 84_300, 1 / 110_900])
    deltas = np.diff(path, axis=1, prepend=path[:, :1])
    heading = (np.degrees(np.arctan2(deltas[:, :, 0] * .76, deltas[:, :, 1])) + 360) % 360
    columns = (np.repeat(trips["trip_id"], POINTS), np.tile(np.arange(POINTS, dtype=np.int16), total),
               np.rint(duration[:, None] * np.linspace(0, 1, POINTS) * 1000).reshape(-1) / 1000,
               (path[:, :, 0] + noise[:, :, 0]).reshape(-1).round(7),
               (path[:, :, 1] + noise[:, :, 1]).reshape(-1).round(7),
               np.maximum(0, (distance / duration)[:, None] + rng.normal(0, .6, (total, POINTS))).reshape(-1).round(2),
               heading.reshape(-1).round(2), accuracy.reshape(-1).round(2),
               rng.normal(25, 12, size=total * POINTS).round(2), rng.random(total * POINTS) < .006)
    return dict(zip(EVENT_COLUMNS, columns))


def write_tables(path, tables, fmt):
    if fmt == "parquet":
        import pyarrow as pa
        import pyarrow.parquet as pq
        writer = None
        try:
            for values in tables:
                table = pa.table(values)
                if writer is None:
                    writer = pq.ParquetWriter(path, table.schema, compression="zstd",
                                               use_dictionary=["split"] if "split" in values else False)
                writer.write_table(table)
        finally:
            if writer:
                writer.close()
        return
    with path.open("wb") as output, gzip.GzipFile(filename="", fileobj=output, mode="wb", mtime=0) as stream:
        with io.TextIOWrapper(stream, encoding="utf-8", newline="") as text:
            writer = csv.writer(text)
            for index, values in enumerate(tables):
                if index == 0:
                    writer.writerow(values)
                writer.writerows(zip(*values.values()))


def run(geometry, output, trips=0, target_bytes=0, per_shard=120_000, fmt="parquet", seed=20261127):
    if trips < 0 or target_bytes < 0 or (trips > 0) == (target_bytes > 0) or per_shard < 1 or seed < 0:
        raise ValueError("Choose exactly one positive trip or byte target and a positive shard size")
    output = Path(output)
    geometry = Path(geometry)
    output.mkdir(parents=True, exist_ok=True)
    manifest_path = output / "dataset-manifest.json"
    if any(output.iterdir()):
        raise ValueError(f"Use an empty output directory: {output}")
    routes = json.loads((geometry / "routes.json").read_text())
    route_manifest = json.loads((geometry / "geometry-manifest.json").read_text())
    if [r["route_id"] for r in routes] != list(range(len(routes))):
        raise ValueError("Route IDs must be unique contiguous integers")
    all_points = np.array([points_for(route) for route in routes])
    fmt_suffix = "parquet" if fmt == "parquet" else "csv.gz"
    for name in ("trips", "telemetry"):
        (output / name).mkdir(exist_ok=True)
    files, bytes_written, written_trips, shard = [], 0, 0, 0
    counts = Counter()
    borough_counts = Counter()
    while (written_trips < trips if trips else bytes_written < target_bytes):
        if target_bytes and shutil.disk_usage(output).free < 512_000_000:
            raise OSError("Insufficient free space to write and verify another shard")
        count = min(per_shard, trips - written_trips) if trips else per_shard
        if target_bytes and bytes_written:
            observed_per_trip = bytes_written / written_trips
            count = min(count, max(500, int((target_bytes - bytes_written) / observed_per_trip * 1.04)))
        trip_rng = np.random.default_rng(np.random.SeedSequence([seed, shard, 0]))
        event_rng = np.random.default_rng(np.random.SeedSequence([seed, shard, 1]))
        batch = trip_batch(trip_rng, routes, written_trips, count)
        counts.update(batch["split"])
        borough_counts.update(batch["borough_code"])
        events = (event_batch(event_rng, {k: v[start:start+2_500] for k, v in batch.items()}, all_points)
                  for start in range(0, count, 2_500))
        for kind, tables, row_count in (("trips", [batch], count), ("telemetry", events, count * POINTS)):
            relative = Path(kind) / f"part-{shard:05d}.{fmt_suffix}"
            path = output / relative
            temporary = path.with_suffix(path.suffix + ".tmp")
            write_tables(temporary, tables, fmt)
            temporary.replace(path)
            size = path.stat().st_size
            files.append({"path": str(relative), "bytes": size, "rows": row_count, "sha256": digest(path),
                          "description": "Trip summary and ETA label" if kind == "trips" else
                          "Timestamped synthetic GPS observations keyed by trip_id and sequence"})
            bytes_written += size
        written_trips += count
        shard += 1
        print(f"{shard:03d} | {written_trips:,} trips | {bytes_written:,} compressed bytes", flush=True)
    manifest = {"seed": seed, "format": fmt, "source": route_manifest["geometry"], "synthetic": True,
                "target_bytes": target_bytes, "data_bytes": bytes_written, "trips": written_trips,
                "events": written_trips * POINTS, "samples_per_trip": POINTS,
                "split_counts": dict(counts), "borough_counts": dict(zip(DISTRICTS, [borough_counts[i] for i in range(5)])),
                "routes_sha256": digest(geometry / "routes.json"), "files": files}
    write_json(manifest_path, manifest, 2)
    return manifest


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--geometry", type=Path, required=True)
    cli.add_argument("--out", type=Path, required=True)
    target = cli.add_mutually_exclusive_group(required=True)
    target.add_argument("--trips", type=int)
    target.add_argument("--target-gb", type=float, help="Decimal GB of compressed trip and telemetry shards")
    cli.add_argument("--per-shard", type=int, default=120_000)
    cli.add_argument("--format", choices=("parquet", "csv.gz"), default="parquet")
    cli.add_argument("--seed", type=int, default=20261127)
    args = cli.parse_args()
    run(args.geometry, args.out, args.trips or 0, int((args.target_gb or 0) * 1e9), args.per_shard, args.format, args.seed)
