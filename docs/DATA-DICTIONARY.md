# BoroughSignal data dictionary

**Origins.** Street shapes come from [NYC Open Data Centerline](https://data.cityofnewyork.us/d/inkn-q76z), published by NYC's Office of Technology and Innovation. BoroughSignal generates the trips, timestamps, weather, congestion, noisy GPS positions, reported altitudes and ETA labels. The model uses a configurable simulator. The 3D buildings are illustrative blocks.

## Road geometry

| File | Contents |
|---|---|
| `roads.geojson` | Citywide WGS84 line parts derived from the city export. A MultiLineString record can produce several parts. |
| `visual-roads.geojson` | Five small borough windows for interactive rendering. |
| `routes.json` | 180 synthetic route definitions sampled from connected street parts. Each route contains a route ID, borough, length in meters, ordered road IDs and a WGS84 polyline. |
| `geometry-manifest.json` | Source link, snapshot SHA-256, normalized counts and file checksums. |

Road properties include the city physical ID, published street name, posted speed in mph when available, directional code (FT, TF, TW or NV), road type, borough and demo district. The route generator follows the source's travel direction when available. It joins rounded endpoints within the demo windows and omits roads marked NV or without a recognized direction. Turn restrictions, levels, real schedules and navigation legality are outside this simulator.

## Trips

| Column | Format and meaning |
|---|---|
| `trip_id` | Sequential synthetic trip ID. Joins to telemetry. |
| `route_id` | Zero-based index into the route catalog. |
| `departure_utc` | Unix seconds. The scenario starts at 2026-01-01 UTC, spanning 60 UTC days. |
| `split` | Chronological train (days 0–41), validation (42–50), test (51–59). |
| `distance_m` | Planned route length in meters. |
| `segment_count` | Count of planned road parts. |
| `departure_hour` | NYC local hour, 0–23. The fixed winter simulation uses UTC−5. |
| `day_of_week` | NYC local weekday, Monday = 0. |
| `weather_code` | Synthetic dry = 0, rain = 1, snow = 2. |
| `congestion_index` | Synthetic predeparture scenario score, 0–1. |
| `borough_code` | Manhattan = 0, Brooklyn = 1, Queens = 2, Bronx = 3, Staten Island = 4. |
| `duration_s` | Simulated final trip duration in seconds. The regression target. |

## Telemetry

| Column | Format and meaning |
|---|---|
| `trip_id`, `sequence` | Compound key. Each trip has 40 fixture observations, ordered 0–39. |
| `offset_s` | Seconds since departure, at millisecond precision, with the final value equal to the trip duration. |
| `longitude`, `latitude` | WGS84 simulated noisy GPS observation. |
| `speed_mps`, `heading_deg` | Simulated speed in meters per second and heading clockwise from north. |
| `accuracy_m` | Synthetic horizontal error scale in meters. |
| `reported_altitude_m` | Synthetic altitude in meters. This field is an instrumentation fixture. |
| `dropped_signal` | Boolean quality flag for testing handling of lost observations. Flagged rows remain present. |

The seven numeric trip features from `distance_m` through `borough_code` are the model input in that exact order. Leave the telemetry stream, final duration, route identifier and trip identifier out of the model features. For new route or new city generalization, make a separate geographic holdout and collect an authorized labeled pilot dataset.

## Reuse and attribution

Published City geometry remains subject to the [NYC Open Data terms](https://data.cityofnewyork.us/stories/s/Terms-of-Use/k9k7-3cje). Credit the source in any public release. Copyright (c) 2026 Syed Zubair Hussain Shah applies to the original contributions. Original synthetic records, trained artifacts and media use [CC BY 4.0](../LICENSE-DATA.md); original software and documentation use [MIT](../LICENSE). Ownership remains with the author. The included Three.js vendor files retain their upstream MIT license. See the dataset license for source-derived exclusions and submission attribution.
