"""Normalize NYC Centerline or create a hand-authored schematic road network."""
import argparse
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import random
import urllib.parse
import urllib.request

SOURCE = "https://data.cityofnewyork.us/d/inkn-q76z"
API = "https://data.cityofnewyork.us/resource/inkn-q76z.geojson"
# Each sample grid is schematic. City import uses neighborhood windows for demo routes
# while retaining the unfiltered citywide layer for visual and GIS use.
DISTRICTS = {
    "Manhattan": (-73.9920, 40.7350, -73.9720, 40.7610),
    "Brooklyn": (-73.9980, 40.6730, -73.9670, 40.7000),
    "Queens": (-73.9350, 40.7360, -73.9030, 40.7670),
    "Bronx": (-73.9280, 40.8090, -73.8950, 40.8400),
    "Staten Island": (-74.1160, 40.6180, -74.0715, 40.6460),
}
NYC_BOROUGHS = {"1": "Manhattan", "2": "Bronx", "3": "Brooklyn", "4": "Queens", "5": "Staten Island"}
CENTER = [-73.9730, 40.7345]
ORIGIN = datetime(2026, 1, 1, tzinfo=timezone.utc)


def digest(path):
    checksum = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            checksum.update(chunk)
    return checksum.hexdigest()


def write_json(path, value, indent=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=indent, allow_nan=False) + "\n")
    temporary.replace(path)


def feature(key, line, **properties):
    return {"type": "Feature", "id": key, "geometry": {"type": "LineString", "coordinates": line},
            "properties": properties}


def schematic():
    result = []
    for borough, (west, south, east, north) in DISTRICTS.items():
        angle = .36 if borough == "Manhattan" else -.19
        coords = {}
        for row in range(15):
            for col in range(10):
                x, y = (col - 4.5) / 11, (row - 7) / 16
                u = x * math.cos(angle) - y * math.sin(angle)
                v = x * math.sin(angle) + y * math.cos(angle)
                coords[row, col] = [round((west + east) / 2 + u * (east - west), 6),
                                    round((south + north) / 2 + v * (north - south), 6)]
        for (row, col), point in coords.items():
            for dr, dc in [(0, 1), (1, 0)]:
                other = coords.get((row + dr, col + dc))
                if other:
                    width = "arterial" if (row % 5 == 0 and dr == 0) or (col % 4 == 0 and dc == 0) else "local"
                    key = f"{borough.lower().replace(' ', '-')}-{row}-{col}-{dr}"
                    result.append(feature(key, [point, other], borough=borough, road_class=width,
                                          source="original_schematic"))
    return result


def fetch_snapshot(path, page_size=5000):
    rows = []
    seen = set()
    cursor = -1
    while True:
        query = urllib.parse.urlencode({"$select": "objectid,physicalid,trafdir,rw_type,boroughcode,full_street_name,posted_speed,nonped,from_level_code,to_level_code,the_geom",
                                        "$where": f"objectid > {cursor}", "$order": "objectid",
                                        "$limit": page_size})
        with urllib.request.urlopen(f"{API}?{query}", timeout=90) as response:
            batch = json.load(response)["features"]
        if not batch:
            break
        for item in batch:
            object_id = int(item["properties"]["objectid"])
            if object_id in seen or object_id <= cursor:
                raise ValueError("Centerline returned duplicate or unordered object IDs")
            seen.add(object_id)
            cursor = object_id
        rows.extend(batch)
        print(f"Fetched {len(rows):,} road records", flush=True)
        if len(batch) < page_size:
            break
    if len(rows) < 90_000:
        raise ValueError(f"Citywide guard expected at least 90,000 roads and got {len(rows):,}")
    write_json(path, {"type": "FeatureCollection", "features": rows})


def city_features(path):
    cities = json.loads(Path(path).read_text())["features"]
    result = []
    for index, item in enumerate(cities):
        geometry = item.get("geometry") or {}
        properties = {k.lower(): v for k, v in item.get("properties", {}).items()}
        lines = geometry.get("coordinates", [])
        if geometry.get("type") == "LineString":
            lines = [lines]
        elif geometry.get("type") != "MultiLineString":
            continue
        for part, line in enumerate(lines):
            points = [[round(float(lon), 6), round(float(lat), 6)] for lon, lat, *_ in line]
            if len(points) < 2 or not all(-74.3 < lon < -73.65 and 40.45 < lat < 41.0 for lon, lat in points):
                continue
            lon, lat = points[len(points) // 2]
            district = next((name for name, (w, s, e, n) in DISTRICTS.items() if w <= lon <= e and s <= lat <= n), "")
            result.append(feature(f"{properties.get('objectid', index)}-{part}", points,
                                  district=district, borough=NYC_BOROUGHS.get(str(properties.get("boroughcode"))),
                                  physicalid=properties.get("physicalid"), street_name=properties.get("full_street_name"),
                                  traffic_direction=properties.get("trafdir"), nyc_road_type=properties.get("rw_type"),
                                  posted_speed_mph=properties.get("posted_speed"), nonped=properties.get("nonped"),
                                  road_class="arterial" if properties.get("rw_type") in {"2", "3"} else "local",
                                  source="nyc_cscl"))
    return result


def segment_m(a, b):
    return math.hypot((b[0] - a[0]) * 111_320 * math.cos(math.radians((a[1] + b[1]) / 2)),
                      (b[1] - a[1]) * 110_900)


def route_catalog(segments, count=36):
    rng = random.Random(721)
    routes = []
    for name in DISTRICTS:
        graph = defaultdict(list)
        for item in segments:
            properties = item["properties"]
            if properties.get("district", properties.get("borough")) != name:
                continue
            if properties.get("source") == "nyc_cscl" and properties.get("traffic_direction") not in {"FT", "TF", "TW"}:
                continue
            line = item["geometry"]["coordinates"]
            a, b = (tuple(round(x, 5) for x in end) for end in (line[0], line[-1]))
            if a == b:
                continue
            direction = properties.get("traffic_direction", "TW")
            if direction in {"FT", "TW"}:
                graph[a].append((b, line, item["id"]))
            if direction in {"TF", "TW"}:
                graph[b].append((a, line[::-1], item["id"]))
        if not graph:
            raise ValueError(f"No usable roads in {name}")
        unique = set()
        starters = sorted(graph)
        for _ in range(count * 100):
            position = rng.choice(starters)
            points, road_ids, visited = [], [], {position}
            for _ in range(rng.randint(7, 17)):
                edges = [edge for edge in graph[position] if edge[0] not in visited]
                if not edges:
                    break
                position, line, road_id = rng.choice(edges)
                visited.add(position)
                points.extend(line if not points else line[1:] if points[-1] == line[0] else line)
                road_ids.append(road_id)
            distance = sum(segment_m(a, b) for a, b in zip(points, points[1:]))
            route_key = tuple(road_ids)
            if distance < 400 or route_key in unique:
                continue
            unique.add(route_key)
            routes.append({"route_id": len(routes), "borough": name, "distance_m": round(distance, 2),
                           "road_ids": road_ids, "coordinates": points})
            if len(unique) == count:
                break
        if len(unique) != count:
            raise ValueError(f"Only {len(unique)} connected routes available for {name}")
    return routes


def build(output, source="schematic", snapshot=None):
    output = Path(output)
    if source == "schematic":
        roads = schematic()
    else:
        if snapshot is None:
            raise ValueError("Provide --snapshot for an existing citywide export")
        roads = city_features(snapshot)
        if len(roads) < 90_000:
            raise ValueError("The citywide geometry failed the minimum road-count check")
    routes = route_catalog(roads)
    root = {"type": "FeatureCollection", "features": roads}
    write_json(output / "roads.geojson", root)
    write_json(output / "routes.json", routes)
    # Exact whole-city background lines remain in GeoJSON. UI subset stays lightweight.
    visual_roads = [item for item in roads if item["properties"].get("district", True)]
    write_json(output / "visual-roads.geojson", {"type": "FeatureCollection", "features": visual_roads})
    manifest = {"geometry": source, "coverage": "five_borough_schematic_districts" if source == "schematic"
                else "citywide_centerlines_with_five_demo_districts", "roads": len(roads), "visual_roads": len(visual_roads),
                "routes": len(routes), "source_url": None if source == "schematic" else SOURCE,
                "snapshot_sha256": digest(snapshot) if snapshot else None,
                "files": {name: digest(output / name) for name in ("roads.geojson", "routes.json", "visual-roads.geojson")}}
    write_json(output / "geometry-manifest.json", manifest, 2)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--source", choices=("schematic", "nyc"), default="schematic")
    parser.add_argument("--snapshot", type=Path)
    parser.add_argument("--download", action="store_true")
    args = parser.parse_args()
    if args.download:
        if args.source != "nyc" or args.snapshot is None:
            parser.error("--download requires --source nyc and --snapshot PATH")
        fetch_snapshot(args.snapshot)
    print(json.dumps(build(args.out, args.source, args.snapshot), indent=2))


if __name__ == "__main__":
    main()
