use axum::{
    extract::{Path, Query, State},
    http::StatusCode,
    response::{sse::Event, IntoResponse, Sse},
    routing::{get, post},
    Json, Router,
};
use serde::{Deserialize, Serialize};
use std::{convert::Infallible, error::Error, fs, sync::Arc, time::Duration};
use tower_http::services::ServeDir;

type Point = [f64; 2];
type Node = (usize, f64, usize, usize, f64, bool, bool);

#[derive(Deserialize)]
struct Model {
    base: f64,
    comparison: String,
    features: Vec<String>,
    trees: Vec<Vec<Node>>,
}

impl Model {
    fn predict(&self, features: &[f64]) -> f64 {
        self.trees.iter().fold(self.base, |sum, tree| {
            let mut index = 0;
            loop {
                let (feature, threshold, left, right, value, is_leaf, _) = tree[index];
                if is_leaf {
                    break sum + value;
                }
                let goes_left = if self.comparison == "lt" {
                    (features[feature] as f32) < threshold as f32
                } else {
                    features[feature] <= threshold
                };
                index = if goes_left { left } else { right };
            }
        })
    }
}

#[derive(Clone, Deserialize)]
struct Route {
    id: u32,
    line: Vec<Point>,
}

#[derive(Deserialize)]
struct Scene {
    routes: Vec<Route>,
}

#[derive(Deserialize)]
struct Demo {
    scenes: Vec<Scene>,
}

#[derive(Deserialize)]
struct Estimate {
    features: Vec<f64>,
}

#[derive(Deserialize)]
struct ReplayOptions {
    speed: Option<f64>,
}

#[derive(Serialize)]
struct Tick {
    progress: f64,
    position: Point,
}

struct App {
    model: Model,
    routes: Vec<Route>,
}

async fn health() -> &'static str {
    "boroughsignal-rust"
}

async fn eta(State(state): State<Arc<App>>, Json(request): Json<Estimate>) -> impl IntoResponse {
    if request.features.len() != state.model.features.len()
        || !request.features.iter().all(|value| value.is_finite())
    {
        return (StatusCode::BAD_REQUEST, Json(serde_json::json!({
            "error": "Submit the seven finite features in model order"
        })));
    }
    (StatusCode::OK, Json(serde_json::json!({
        "eta_s": state.model.predict(&request.features)
    })))
}

fn distance(a: Point, b: Point) -> f64 {
    (b[0] - a[0]).hypot(b[1] - a[1])
}

fn cumulative(line: &[Point]) -> Vec<f64> {
    let mut result = vec![0.0];
    for pair in line.windows(2) {
        result.push(result.last().expect("initial point") + distance(pair[0], pair[1]));
    }
    result
}

fn interpolate(line: &[Point], distances: &[f64], progress: f64) -> Point {
    let target = distances[distances.len() - 1] * progress.clamp(0.0, 1.0);
    let index = distances.partition_point(|&value| value < target).clamp(1, line.len() - 1);
    let length = distances[index] - distances[index - 1];
    let fraction = if length > 0.0 { (target - distances[index - 1]) / length } else { 0.0 };
    let (a, b) = (line[index - 1], line[index]);
    [a[0] + (b[0] - a[0]) * fraction, a[1] + (b[1] - a[1]) * fraction]
}

async fn track(
    State(state): State<Arc<App>>,
    Path(id): Path<u32>,
    Query(options): Query<ReplayOptions>,
) -> Result<impl IntoResponse, StatusCode> {
    let route = state.routes.iter().find(|route| route.id == id).cloned()
        .ok_or(StatusCode::NOT_FOUND)?;
    let speed = options.speed.unwrap_or(1.0);
    if !speed.is_finite() || !(0.5..=4.0).contains(&speed) {
        return Err(StatusCode::BAD_REQUEST);
    }
    let distances = cumulative(&route.line);
    let stream = async_stream::stream! {
        let mut clock = tokio::time::interval(Duration::from_secs_f64(0.15 / speed));
        clock.set_missed_tick_behavior(tokio::time::MissedTickBehavior::Skip);
        for index in 0..=120 {
            clock.tick().await;
            let progress = f64::from(index) / 120.0;
            let tick = Tick { progress, position: interpolate(&route.line, &distances, progress) };
            yield Ok::<Event, Infallible>(Event::default().json_data(tick).expect("finite path"));
        }
    };
    Ok(Sse::new(stream))
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    let web = std::env::var("BOROUGHSIGNAL_WEB").unwrap_or_else(|_| "web".into());
    let model_path = std::env::var("BOROUGHSIGNAL_MODEL").unwrap_or_else(|_| "model/eta-model.json".into());
    let bind = std::env::var("BOROUGHSIGNAL_BIND").unwrap_or_else(|_| "127.0.0.1:8787".into());
    let model: Model = serde_json::from_str(&fs::read_to_string(model_path)?)?;
    let demo: Demo = serde_json::from_str(&fs::read_to_string(format!("{web}/demo-data.json"))?)?;
    let routes: Vec<Route> = demo.scenes.into_iter().flat_map(|scene| scene.routes).collect();
    if routes.iter().any(|route| route.line.len() < 2) {
        return Err("Each replay route must have at least two points".into());
    }
    let app = Router::new()
        .route("/api/health", get(health))
        .route("/api/eta", post(eta))
        .route("/api/track/{id}", get(track))
        .fallback_service(ServeDir::new(web))
        .with_state(Arc::new(App { model, routes }));
    let listener = tokio::net::TcpListener::bind(&bind).await?;
    println!("BoroughSignal running at http://{bind}");
    axum::serve(listener, app).await?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[derive(Deserialize)]
    struct Probe {
        features: Vec<f64>,
        expected_s: f64,
    }

    #[test]
    fn route_progress_uses_distance() {
        let points = [[0., 0.], [1., 0.], [1., 3.]];
        let distances = cumulative(&points);
        assert_eq!(interpolate(&points, &distances, 0.5), [1., 1.]);
        assert_eq!(interpolate(&points, &distances, 1.0), [1., 3.]);
    }

    #[test]
    fn model_matches_python_export() {
        let model: Model = serde_json::from_str(include_str!("../../model/eta-model.json")).unwrap();
        let probes: Vec<Probe> = serde_json::from_str(include_str!("../../model/parity-fixture.json")).unwrap();
        assert_eq!(probes.len(), 32);
        for probe in probes {
            assert!((model.predict(&probe.features) - probe.expected_s).abs() < 0.005);
        }
    }
}
