import {cumulative, createCanvas, positionAt} from "./scene.js";
import {createThree} from "./three-view.js";

const element = id => document.getElementById(id);
const elements = Object.fromEntries(["viewport","borough","route","speed","start","eta","progress","percent","status",
  "map-borough","conditions","mode","renderer","geometry","view"].map(id => [id, element(id)]));
const query = new URLSearchParams(location.search);
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
const weather = ["Dry", "Rain", "Snow"];
let map, scene, route, lineDistances, animation, events, position, useRust = false, generation = 0, follow = false;

function cancel() {
  generation++;
  cancelAnimationFrame(animation);
  if (events) events.close();
  events = undefined;
}

function update(progress, point) {
  position = point ?? positionAt(route.line, lineDistances, progress);
  map.update(position);
  const value = Math.floor(progress * 100);
  elements.progress.value = value;
  elements.percent.textContent = `${value}%`;
}

function formatEta(seconds) {
  return `${Math.floor(seconds / 60)}m ${String(Math.floor(seconds % 60)).padStart(2,"0")}s`;
}

function setRoute() {
  cancel();
  const id = generation;
  route = scene.routes[Number(elements.route.value)];
  lineDistances = cumulative(route.line);
  map.load(scene, route);
  update(0);
  elements.eta.textContent = formatEta(route.eta_s);
  elements.conditions.textContent = `${(route.features[0]/1000).toFixed(2)} km · ${weather[route.features[4]]} · ${route.features[3] < 5 ? "Weekday" : "Weekend"}`;
  elements.status.textContent = "Ready to replay";
  elements.start.textContent = "▶︎ Start replay";
  if (useRust) {
    fetch("./api/eta",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({features:route.features})})
      .then(response => response.ok ? response.json() : null)
      .then(data => { if (id === generation && Number.isFinite(data?.eta_s)) elements.eta.textContent = formatEta(data.eta_s); })
      .catch(() => {});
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
      if (last < 1) browserReplay(speed,last);
    };
  } else browserReplay(speed);
}

async function initialize() {
  const inline = element("inline-demo-data");
  const data = inline ? JSON.parse(inline.textContent) : await (async () => {
    const response = await fetch("./demo-data.json");
    if (!response.ok) throw Error(`Demo data returned HTTP ${response.status}`);
    return response.json();
  })();
  map = createCanvas(elements.viewport);
  elements.renderer.textContent = "Offline preview";
  elements.geometry.textContent = data.geometry === "schematic" ? "Schematic streets" : "NYC Open Data roads";
  elements.borough.replaceChildren(...data.scenes.map((item,index) => new Option(item.borough,index)));
  elements.borough.addEventListener("change", () => setBorough(data));
  elements.route.addEventListener("change", setRoute);
  elements.speed.addEventListener("change", setRoute);
  elements.start.addEventListener("click", replay);
  elements.view.addEventListener("click", () => {
    follow = !follow;
    elements.view.setAttribute("aria-pressed", String(follow));
    elements.view.textContent = follow ? "Overview" : "Follow vehicle";
    map.setFollow(follow);
    if (position) map.update(position);
  });
  setBorough(data);
  for (const name of ["borough","route","start","view"]) elements[name].disabled = false;
  if (!inline) fetch("./api/health").then(async response => {
    if (response.ok && (await response.text()).trim() === "boroughsignal-rust") {
      useRust = true;
      elements.mode.textContent = "Rust tracker connected";
    }
  }).catch(() => {});
  if (query.get("renderer") !== "canvas") {
    const url = "https://cdn.jsdelivr.net/npm/three@0.180.0/build/three.module.js";
    try {
      let THREE;
      try { THREE = await import("./vendor/three.module.min.js"); }
      catch { THREE = await import(url); }
      const previous = map;
      map = createThree(elements.viewport,THREE);
      previous.dispose();
      map.setFollow(follow);
      map.load(scene,route);
      if (position) map.update(position);
      elements.renderer.textContent = "Three.js";
    } catch {
      elements.renderer.textContent = "Offline preview";
    }
  }
}

initialize().catch(error => {
  elements.status.textContent = "Could not load map data";
  console.error(error);
});
