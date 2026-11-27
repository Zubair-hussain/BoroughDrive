"""Build the standalone browser demo from geometry and the portable model."""
import argparse
import json
from pathlib import Path

from pipeline.generate import FEATURES
from pipeline.roads import CENTER, DISTRICTS, segment_m, write_json
from pipeline.train import infer


def build(geometry, model_path, output):
    geometry = Path(geometry)
    roads = json.loads((geometry / "visual-roads.geojson").read_text())["features"]
    routes = json.loads((geometry / "routes.json").read_text())
    streets = {}
    for road in roads:
        name = road["properties"].get("street_name")
        if name:
            coordinates = road["geometry"]["coordinates"]
            for a, b in zip(coordinates, coordinates[1:]):
                streets[tuple(sorted((tuple(a), tuple(b))))] = name
    provenance = json.loads((geometry / "geometry-manifest.json").read_text())
    model = json.loads(Path(model_path).read_text())
    scenes = []
    for code, (borough, bounds) in enumerate(DISTRICTS.items()):
        west, south, east, north = bounds
        midpoint = [(west + east) / 2, (south + north) / 2]
        def project(point):
            x = segment_m(midpoint, [point[0], midpoint[1]]) * (1 if point[0] >= midpoint[0] else -1)
            z = segment_m(midpoint, [midpoint[0], point[1]]) * (-1 if point[1] >= midpoint[1] else 1)
            return [round(x / 100, 3), round(z / 100, 3)]
        network = [{"line": [project(point) for point in road["geometry"]["coordinates"]],
                    "arterial": road["properties"].get("road_class") == "arterial"}
                   for road in roads if road["properties"].get("district", road["properties"].get("borough")) == borough]
        selected = [route for route in routes if route["borough"] == borough][:5]
        options = []
        for i, route in enumerate(selected):
            example = [route["distance_m"], len(route["road_ids"]), 17 if i % 2 == 0 else 11,
                       3, i % 3, round(.30 + i * .12, 2), code]
            baseline = infer(model, example)
            coordinates = route["coordinates"]
            names = [streets.get(tuple(sorted((tuple(a), tuple(b)))))
                     for a, b in zip(coordinates, coordinates[1:])]
            options.append({"id": route["route_id"], "name": f"Route {i+1:02}", "features": example,
                            "eta_s": round(baseline, 2), "line": [project(p) for p in coordinates],
                            "streets": names})
        scenes.append({"borough": borough, "roads": network, "routes": options})
    write_json(output, {"name": "BoroughSignal", "geometry": provenance["geometry"], "features": list(FEATURES),
                        "center": CENTER, "scenes": scenes})


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--geometry", required=True)
    cli.add_argument("--model", required=True)
    cli.add_argument("--out", required=True)
    args = cli.parse_args()
    build(args.geometry, args.model, args.out)
