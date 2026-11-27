# BoroughSignal portfolio case study

## Page fields

| Field | Copy |
|---|---|
| Suggested route | `/projects/boroughsignal` |
| Browser title | BoroughSignal — NYC 3D Fleet Tracking and ETA Prediction |
| Meta description | Replay 3D fleet routes across New York City. Explore synthetic GPS data, a Rust tracking backend and a reproducible delivery ETA benchmark. |
| Open Graph title | BoroughSignal — 3D Fleet Navigation for NYC |
| Open Graph description | Watch a simulated NYC fleet trip in three views, then explore the GPS dataset and delivery ETA model behind the replay. |
| Thumbnail | `media/BoroughSignal-Cover.png` |
| Thumbnail alt | BoroughSignal Traffic view shows an indigo route lane, nearby simulated cars, and a trip panel with the next turn and estimated arrival time. |
| Demo video | `media/BoroughSignal-Explainer.mp4` with the generated `BoroughSignal-Explainer.vtt` text track from the portfolio staging folder |
| Primary call to action | Schedule a call |
| Secondary call to action | Try the fleet replay |

## Copy for the project page

# BoroughSignal

**A 3D New York City fleet tracker, with a reproducible ETA benchmark.**

I built a fleet replay prototype that makes it easy to follow a simulated vehicle and understand how its ETA changes along a route. The browser can switch between Traffic, City and overhead Route views during the same trip. Street geometry comes from NYC Open Data. The vehicles and GPS telemetry are simulated.

**What I built.** I generated 6,000 synthetic trips and 240,000 position observations over 180 routes, prepared NYC road geometry for Three.js, and added a Rust service for playback and ETA requests. The standalone demo can replay a route offline. A Python notebook reproduces the dataset checks and ETA benchmark.

**What I measured.** On 875 held-out simulated trips, the gradient-boosted model achieved a mean absolute error of 14.89 seconds. The historical median for each route scored 28.67 seconds on the same test set. The results describe this simulator and split.

**Want a fleet dashboard, route replay tool, or delivery ETA prototype?** Schedule a call to discuss your data, routes, and workflow.

## Place the assets and links

Put the silent walkthrough and **Try the fleet replay** near the top of the case study. Lower on the page, link directly to the dataset on Kaggle and Hugging Face, the Kaggle notebook, and the Hugging Face model when each public URL exists. Point the case-study CTA at your real scheduling page, or the existing contact destination if scheduling is handled there.

Set the canonical and Open Graph URLs to the actual deployed case-study URL. Use an absolute image URL for the cover. Add a normal project link from your portfolio home page, then confirm the case study is reachable and indexable after deployment. Use one descriptive title and meta description for that page. [Google Search Central SEO guide](https://developers.google.com/search/docs/fundamentals/seo-starter-guide)
