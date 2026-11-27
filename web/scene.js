export function distance(a, b) {
  return Math.hypot(a[0] - b[0], a[1] - b[1]);
}

export function cumulative(line) {
  return line.reduce((lengths, point, index) => {
    if (index) lengths.push(lengths[index - 1] + distance(point, line[index - 1]));
    return lengths;
  }, [0]);
}

export function positionAt(line, lengths, progress) {
  const target = lengths.at(-1) * Math.max(0, Math.min(1, progress));
  let end = lengths.findIndex(length => length >= target);
  if (end < 1) end = target === 0 ? 1 : line.length - 1;
  const width = lengths[end] - lengths[end - 1];
  const t = width ? (target - lengths[end - 1]) / width : 0;
  return line[end - 1].map((value, axis) => value + (line[end][axis] - value) * t);
}

export function headingAt(line, lengths, progress, spread = .07) {
  const offset = spread / lengths.at(-1);
  const a = positionAt(line, lengths, progress - offset);
  const b = positionAt(line, lengths, progress + offset);
  const span = distance(a, b) || 1;
  return [(b[0] - a[0]) / span, (b[1] - a[1]) / span];
}

export function routeTurns(route, lengths) {
  const total = lengths.at(-1);
  const turns = [];
  for (let i = 1; i < route.line.length - 1; i++) {
    const at = lengths[i];
    if (at < .04 || total - at < .04 || lengths[i] === lengths[i - 1]) continue;
    const before = positionAt(route.line, lengths, (at - .068) / total);
    const next = positionAt(route.line, lengths, (at + .068) / total);
    const [x, z] = route.line[i];
    const [ax, az, bx, bz] = [x - before[0], z - before[1], next[0] - x, next[1] - z];
    if (Math.min(Math.hypot(ax, az), Math.hypot(bx, bz)) < .018) continue;
    const angle = Math.atan2(ax * bz - az * bx, ax * bx + az * bz);
    if (Math.abs(angle) < .67) continue;
    const previous = turns.at(-1);
    const instruction = {
      at, point: route.line[i], street: route.streets?.slice(i).find(Boolean),
      type: angle > 0 ? "right" : "left", magnitude: Math.abs(angle),
    };
    if (previous && at - previous.at < .1) {
      if (instruction.magnitude > previous.magnitude) turns[turns.length - 1] = instruction;
    } else {
      turns.push(instruction);
    }
  }
  return turns;
}

export function createRouteMap(canvas) {
  const context = canvas.getContext("2d");
  const layer = document.createElement("canvas");
  let roads, route, marker, project, width, height;

  function stroke(ctx, line, width, color) {
    ctx.beginPath();
    line.forEach((point, i) => {
      if (i) ctx.lineTo(...project(point));
      else ctx.moveTo(...project(point));
    });
    ctx.lineWidth = width;
    ctx.strokeStyle = color;
    ctx.stroke();
  }

  function pin(ctx, point, radius, fill, outline) {
    ctx.beginPath();
    ctx.arc(...project(point), radius, 0, Math.PI * 2);
    ctx.fillStyle = fill;
    ctx.fill();
    ctx.strokeStyle = outline;
    ctx.lineWidth = 2;
    ctx.stroke();
  }

  function render() {
    if (!route || !project) return;
    context.clearRect(0, 0, width, height);
    context.drawImage(layer, 0, 0, width, height);
    if (marker) pin(context, marker, 4.7, "#a7f7cb", "#143728");
  }

  function resize() {
    if (!route) return;
    ({width, height} = canvas.getBoundingClientRect());
    if (!width || !height) return;
    const density = Math.min(devicePixelRatio, 2);
    canvas.width = layer.width = Math.round(width * density);
    canvas.height = layer.height = Math.round(height * density);
    const base = layer.getContext("2d");
    base.setTransform(density, 0, 0, density, 0, 0);
    context.setTransform(density, 0, 0, density, 0, 0);
    const xs = route.line.map(point => point[0]), zs = route.line.map(point => point[1]);
    const west = Math.min(...xs), east = Math.max(...xs);
    const north = Math.min(...zs), south = Math.max(...zs);
    const zoom = Math.min((width - 42) / Math.max(east-west, 1), (height - 42) / Math.max(south-north, 1));
    project = ([x,z]) => [width / 2 + (x - (east + west) / 2) * zoom,
                           height / 2 + (z - (north + south) / 2) * zoom];
    base.fillStyle = "#111725";
    base.fillRect(0, 0, width, height);
    for (const road of roads) stroke(base, road.line, road.arterial ? 1.5 : .85, road.arterial ? "#475370" : "#333e56");
    base.lineCap = "round";
    base.lineJoin = "round";
    stroke(base, route.line, 7, "#386c68");
    stroke(base, route.line, 2.7, "#b0f4d3");
    pin(base, route.line.at(-1), 4, "#d9d0ff", "#3d325c");
    base.font = "10px system-ui";
    base.fillStyle = "#b0bad4";
    base.fillText("↑ N", 10, 17);
    render();
  }

  const observer = new ResizeObserver(resize);
  observer.observe(canvas);
  return {
    load(scene, next) {
      roads = scene.roads;
      route = next;
      marker = route.line[0];
      resize();
    },
    update(point) {
      marker = point;
      render();
    },
  };
}

export function buildings(roads) {
  const placed = new Map();
  for (let i = 0; i < roads.length; i++) {
    const {line} = roads[i];
    const [a, b] = [line[0], line.at(-1)];
    const d = distance(a, b);
    if (d < 0.7) continue;
    const unit = [(b[0] - a[0]) / d, (b[1] - a[1]) / d];
    const offset = .32 + (i % 7) * .02;
    const x = (a[0] + b[0]) / 2 - unit[1] * offset;
    const z = (a[1] + b[1]) / 2 + unit[0] * offset;
    const key = [Math.round(x * 2), Math.round(z * 2)].join(",");
    if (!placed.has(key)) {
      placed.set(key, [x, z, Math.min(.49, d * .39), .24 + (i % 4) * .035, .12 + (i % 13) * .046]);
    }
  }
  return [...placed.values()];
}

export function createCanvas(host) {
  const canvas = document.createElement("canvas");
  host.replaceChildren(canvas);
  const context = canvas.getContext("2d");
  let scene, route, marker, blocks, width, height, scale, follow = false;
  function project(x, y, z) {
    if (follow && marker) { x = (x-marker[0])*2; z = (z-marker[1])*2; }
    const cos = .927, sin = .375;
    const px = x * cos - z * sin;
    const pz = x * sin + z * cos;
    const perspective = Math.max(.52, 1 + pz * .027);
    return [width * .5 + scale * px * perspective, height * .48 + scale * (pz * .52 - y) * perspective];
  }
  function polygon(points, color) {
    context.beginPath();
    points.forEach((p, i) => i ? context.lineTo(...p) : context.moveTo(...p));
    context.closePath();
    context.fillStyle = color;
    context.fill();
  }
  function path(line, color, lineWidth, elevation = .03) {
    context.beginPath();
    line.forEach(([x, z], i) => {
      const p = project(x, elevation, z);
      if (i) context.lineTo(...p);
      else context.moveTo(...p);
    });
    context.lineWidth = lineWidth;
    context.strokeStyle = color;
    context.stroke();
  }
  function render() {
    if (!scene) return;
    const gradient = context.createLinearGradient(0, 0, 0, height);
    gradient.addColorStop(0, "#132b38");
    gradient.addColorStop(1, "#081a27");
    context.fillStyle = gradient;
    context.fillRect(0, 0, width, height);
    context.save();
    for (let i = -32; i <= 32; i += 2) {
      path([[i, -22], [i, 22]], "#24414d", .65, 0);
      path([[-32, i], [32, i]], "#24414d", .65, 0);
    }
    for (const road of scene.roads) path(road.line, road.arterial ? "#5e8090" : "#3a5664", road.arterial ? 2.4 : 1.3);
    for (const [x, z, w, d, h] of blocks) {
      const corners = [[x-w,z-d],[x+w,z-d],[x+w,z+d],[x-w,z+d]];
      const ground = corners.map(([u, v]) => project(u, 0, v));
      const roof = corners.map(([u, v]) => project(u, h, v));
      polygon([ground[1], ground[2], roof[2], roof[1]], "#1c3b49");
      polygon([ground[2], ground[3], roof[3], roof[2]], "#102b3a");
      polygon(roof, h >= .5 ? "#3d6470" : "#2d505c");
    }
    if (route) {
      context.lineJoin = "round";
      context.lineCap = "round";
      context.shadowBlur = 16;
      context.shadowColor = "#77ffc5bb";
      path(route.line, "#357e6e", 11, .07);
      path(route.line, "#a1fbcc", 3.6, .1);
      context.shadowBlur = 0;
      const destination = project(route.line.at(-1)[0], .1, route.line.at(-1)[1]);
      context.beginPath();
      context.arc(...destination, 4, 0, Math.PI * 2);
      context.fillStyle = "#edfff7";
      context.fill();
    }
    if (marker) {
      const p = project(marker[0], .14, marker[1]);
      context.beginPath();
      context.arc(...p, 9, 0, Math.PI * 2);
      context.fillStyle = "#082820";
      context.fill();
      context.lineWidth = 2;
      context.strokeStyle = "#92faca";
      context.stroke();
      context.beginPath();
      context.arc(...p, 4, 0, Math.PI * 2);
      context.fillStyle = "#baffd8";
      context.fill();
    }
    context.restore();
  }
  function resize() {
    ({width, height} = host.getBoundingClientRect());
    const ratio = Math.min(devicePixelRatio, 2);
    canvas.width = Math.max(1, Math.round(width * ratio));
    canvas.height = Math.max(1, Math.round(height * ratio));
    context.setTransform(ratio, 0, 0, ratio, 0, 0);
    scale = Math.min(width / 41, height / 22.5);
    render();
  }
  const observer = new ResizeObserver(resize);
  observer.observe(host);
  resize();
  return {
    load(next, nextRoute) {
      scene = next;
      route = nextRoute;
      marker = route.line[0];
      blocks = buildings(scene.roads).sort((a,b) => (a[0]-b[0])*.375 + (a[1]-b[1])*.927);
      render();
    },
    update(point) { marker = point; render(); },
    setView(mode) { follow = mode !== "route"; render(); },
    dispose() { observer.disconnect(); canvas.remove(); }
  };
}
