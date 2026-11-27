import {cumulative, createCanvas, createRouteMap, positionAt, routeTurns} from "./scene.js";
import {createThree} from "./three-view.js";

const element = id => document.getElementById(id);
const elements = Object.fromEntries([
  "viewport", "borough", "route", "speed", "start", "eta", "remaining", "progress", "percent",
  "status", "map-borough", "conditions", "mode", "renderer", "geometry", "view", "drive",
  "route-map", "direction-icon", "maneuver", "street", "turn-distance", "vehicle-speed",
].map(id => [id, element(id)]));
const query = new URLSearchParams(location.search);
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
const weather = ["Dry", "Rain", "Snow"];
const miniMap = createRouteMap(elements["route-map"]);
let map, scene, route, lineDistances, turns, animation, events, position, eta;
let progressValue = 0, useRust = false, generation = 0, follow = true, playing = false;

function cancel() {
  generation++;
  cancelAnimationFrame(animation);
  if (events) events.close();
  events = undefined;
  playing = false;
}

function formatEta(seconds) {
  return `${Math.floor(seconds / 60)}m ${String(Math.floor(seconds % 60)).padStart(2, "0")}s`;
}

function formatDistance(meters) {
  return meters >= 1000 ? `${(meters / 1000).toFixed(2)} km` : `${Math.round(meters)} m`;
}

function streetLabel(value) {
  return value?.toLowerCase().replace(/\s+/g, " ").replace(/\b[a-z]/g, letter => letter.toUpperCase());
}

function updateGuidance(progress) {
  const along = progress * lineDistances.at(-1);
  const next = turns.find(turn => turn.at >= along - .017);
  const icon = elements["direction-icon"];
  if (progress === 1) {
    icon.textContent = "✓";
    elements.maneuver.textContent = "Destination reached";
    elements.street.textContent = streetLabel(route.streets?.at(-1)) || scene.borough;
    elements["turn-distance"].textContent = "Trip complete";
    return;
  }
  icon.textContent = next ? (next.type === "left" ? "↰" : "↱") : "↑";
  elements.maneuver.textContent = next ? `Turn ${next.type}` : "Continue to destination";
  elements.street.textContent = streetLabel(next?.street ?? route.streets?.at(-1)) || "Planned route";
  elements["turn-distance"].textContent = formatDistance(Math.max(0, ((next?.at ?? lineDistances.at(-1))-along)*100));
}

function update(progress, point) {
  progressValue = progress;
  position = point ?? positionAt(route.line, lineDistances, progress);
  map.update(position, progress);
  miniMap.update(position);
  const value = Math.floor(progress * 100);
  elements.progress.value = value;
  elements.percent.textContent = `${value}%`;
  elements.remaining.textContent = formatDistance(route.features[0] * (1-progress));
  elements.eta.textContent = formatEta(Math.max(0, eta * (1-progress)));
  const cruising = Math.min(49, Math.round(route.features[0] * 2.23694 / Math.max(1, eta)));
  elements["vehicle-speed"].textContent = playing && progress < 1 ? String(cruising) : "0";
  updateGuidance(progress);
}

function setRoute() {
  cancel();
  const id = generation;
  route = scene.routes[Number(elements.route.value)];
  eta = route.eta_s;
  lineDistances = cumulative(route.line);
  turns = routeTurns(route, lineDistances);
  map.load(scene, route);
  miniMap.load(scene, route);
  update(0);
  elements.conditions.textContent = `${formatDistance(route.features[0])} total · ${weather[route.features[4]]}`;
  elements.status.textContent = "Ready to replay";
  elements.start.textContent = "Start replay";
  if (useRust) {
    fetch("./api/eta", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({features:route.features})})
      .then(response => response.ok ? response.json() : null)
      .then(data => {
        if (id === generation && Number.isFinite(data?.eta_s)) {
          eta = data.eta_s;
          elements.eta.textContent = formatEta(eta * (1-progressValue));
        }
      }).catch(() => {});
  }
}

function setBorough(data) {
  scene = data.scenes[Number(elements.borough.value)];
  elements["map-borough"].textContent = scene.borough;
  elements.route.replaceChildren(...scene.routes.map((item,index) => new Option(item.name,index)));
  setRoute();
}

function complete() {
  if (events) events.close();
  events = undefined;
  playing = false;
  elements.status.textContent = "Delivered";
  elements.start.textContent = "↻ Replay again";
}

function browserReplay(speed, from = 0) {
  const start = performance.now();
  const duration = (reducedMotion ? 1000 : 18000) / speed;
  function tick(now) {
    const progress = Math.min(1, from + (now-start) / duration);
    update(progress);
    if (progress < 1) animation = requestAnimationFrame(tick);
    else complete();
  }
  animation = requestAnimationFrame(tick);
}

function replay() {
  cancel();
  playing = true;
  update(0);
  elements.status.textContent = "In transit";
  elements.start.textContent = "↻ Restart replay";
  const speed = Number(elements.speed.value);
  if (useRust && !reducedMotion) {
    const source = new EventSource(`./api/track/${route.id}?speed=${speed}`);
    events = source;
    let last = 0;
    source.onmessage = event => {
      if (events !== source) return;
      const tick = JSON.parse(event.data);
      last = tick.progress;
      update(last, tick.position);
      if (last >= 1) complete();
    };
    source.onerror = () => {
      if (events !== source) return;
      source.close();
      events = undefined;
      if (last < 1) browserReplay(speed, last);
    };
  } else browserReplay(speed);
}

function setCamera(drive) {
  follow = drive;
  elements.drive.setAttribute("aria-pressed", String(drive));
  elements.view.setAttribute("aria-pressed", String(!drive));
  map.setFollow(drive);
  map.update(position, progressValue);
}

async function initialize() {
  const inline = element("inline-demo-data");
  const data = inline ? JSON.parse(inline.textContent) : await (async () => {
    const response = await fetch("./demo-data.json");
    if (!response.ok) throw Error(`Demo data returned HTTP ${response.status}`);
    return response.json();
  })();
  map = createCanvas(elements.viewport);
  map.setFollow(follow);
  elements.renderer.textContent = "Canvas preview";
  elements.geometry.textContent = data.geometry === "schematic" ? "Schematic streets" : "NYC Open Data roads";
  elements.borough.replaceChildren(...data.scenes.map((item,index) => new Option(item.borough,index)));
  elements.borough.addEventListener("change", () => setBorough(data));
  elements.route.addEventListener("change", setRoute);
  elements.speed.addEventListener("change", setRoute);
  elements.start.addEventListener("click", replay);
  elements.drive.addEventListener("click", () => setCamera(true));
  elements.view.addEventListener("click", () => setCamera(false));
  setBorough(data);
  for (const name of ["borough", "route", "start", "view", "drive"]) elements[name].disabled = false;
  if (!inline) fetch("./api/health").then(async response => {
    if (response.ok && (await response.text()).trim() === "boroughsignal-rust") {
      useRust = true;
      elements.mode.textContent = "Rust tracker connected";
    }
  }).catch(() => {});
  if (query.get("renderer") !== "canvas") {
    try {
      const THREE = await import("./vendor/three.module.min.js");
      const next = createThree(elements.viewport, THREE);
      next.setFollow(follow);
      next.load(scene, route);
      next.update(position, progressValue);
      map.dispose();
      map = next;
      elements.renderer.textContent = "Three.js";
    } catch (error) {
      console.warn("WebGL preview fell back to Canvas.", error);
    }
  }
}

initialize().catch(error => {
  elements.status.textContent = "Could not load map data";
  console.error(error);
});
