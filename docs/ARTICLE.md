# Tesla’s GTA-Style Reality View Inspired My NYC Fleet Tracker

A customer asks where their delivery is. The support team checks a dashboard, sees a dot sitting still, and gives the only update they have: “It’s on its way.” When the vehicle is moving, what the customer actually wants to know is where it’s headed and when it will arrive.

That was my first thought when I saw Tesla’s **Reality View**. Tesla introduced the feature with FSD V15 on November 21, 2026. It shows a live overhead visualization and puts upcoming turns directly into the scene. The camera angle looks like something out of GTA. The part I wanted to explore was how much a useful view could tell you in a few seconds. [Tesla’s introduction](https://www.youtube.com/watch?v=eNBqkc7V1nU)

I built **BoroughSignal**, a delivery-tracking prototype using New York City street geometry, simulated fleet data, a Rust replay service and a Three.js client. The interactive sample has routes in Manhattan, Brooklyn, Queens, the Bronx and Staten Island.

## Try the tracker

Open `BoroughSignal-Demo.html` in a WebGL-capable browser. Pick a borough and route, check the predicted trip time, then hit **Start replay**. Start in **Traffic** to see nearby simulated vehicles and the highlighted path. Switch to **City** for a street-level view or **Route** to see the whole trip from above. The same turn card and ETA stay in sync as you change views. You can speed up replay independently from the ETA.

Then switch to Brooklyn, pick **Route 03**, and replay at **2×**. This is the kind of flow I’d put in front of a dispatch team: select a vehicle, understand its route and check what the customer sees.

## Where the streets came from

The City of New York publishes a street centerline export with road geometry and traffic direction. I normalized 122,331 source records into **136,825** line parts for GIS use and picked smaller neighborhoods for the browser demo. I sampled 180 connected paths and generated **6,000 trips and 240,000 GPS-like observations**. The route geometry follows real streets. The positions, weather, congestion and travel times come from the simulator. The 3D traffic, lanes and buildings illustrate the driving scene. [NYC Open Data Centerline](https://data.cityofnewyork.us/d/inkn-q76z)

The sample is for prototyping a tracking interface and stress-testing a data pipeline. A production ETA would need authorized fleet data and an evaluation that reflects where and when that fleet actually drives.

## Why Discord moved a service to Rust

Discord’s **Read States** service tracks which messages users have read. Its Go version was usually fast, but it periodically hit latency spikes that Discord traced to garbage collection scanning a large cache. In 2020, the team wrote about moving that service to Rust and seeing the spikes disappear in load tests. They also made follow-up changes to caching, memory copies and metrics. [Discord Engineering](https://discord.com/blog/why-discord-is-switching-from-go-to-rust)

I took a specific design idea from that post. In BoroughSignal the tracker owns route playback and streams distance-based position updates. Three.js owns how they look. That split leaves a useful measurement for a pilot: how much processing delay and jitter appears when several vehicles are replayed at once? Service timing, network delivery and rendering each deserve their own measurements.

## What the ETA model learned

I trained a gradient-boosted tree model with predeparture features such as route length, local time, weather and a congestion input. I gave the baseline the median duration previously observed for that route. The test window was later than the training and validation windows.

| On 875 held-out simulated trips | Mean absolute ETA error |
|---|---:|
| Historical median by route | 28.67 s |
| BoroughSignal ETA model | 14.89 s |

These results measure how well the model predicts trips produced by this simulator. They give me a reproducible starting point for swapping the simulator out for a client's own data.

## Make your own version

The starter package includes the Parquet files, a file-by-file manifest, a portable ETA model, and a notebook that validates the data and trains a fresh model. The GPU section compares XGBoost on CPU and CUDA using the same rows and settings. To try a different city, replace the street layer, regenerate the route catalog, then run the notebook on a later time window.

**Need a delivery-tracking dashboard or an ETA prototype for your own fleet? [Work with Zubair](https://zubairhussain.xyz/).**
