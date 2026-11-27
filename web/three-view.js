import {buildings, cumulative, distance, headingAt, positionAt, routeTurns} from "./scene.js";

const HALF_ROAD = .094;
const DRIVE_LANE = .019;
const STREET_STEP = .046;

function ribbon(line, width, y, out) {
  if (line.length < 2) return;
  const edges = line.map(([x, z], i) => {
    const a = line[Math.max(0, i - 1)];
    const b = line[Math.min(line.length - 1, i + 1)];
    const length = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
    const dx = (b[1] - a[1]) * width / length;
    const dz = (a[0] - b[0]) * width / length;
    return [[x + dx, y, z + dz], [x - dx, y, z - dz]];
  });
  for (let i = 1; i < edges.length; i++) {
    const [[a, b], [c, d]] = [edges[i - 1], edges[i]];
    out.push(...a, ...b, ...c, ...c, ...b, ...d);
  }
}

function pointAlong(line, steps, along, offset = 0) {
  const progress = along / steps.at(-1);
  const [x, z] = positionAt(line, steps, progress);
  if (!offset) return [x, z];
  const [dx, dz] = headingAt(line, steps, progress, .024);
  return [x - dz * offset, z + dx * offset];
}

function facadeTexture(THREE) {
  const canvas = document.createElement("canvas");
  canvas.width = 64;
  canvas.height = 96;
  const ctx = canvas.getContext("2d");
  const background = ctx.createLinearGradient(0, 0, 64, 96);
  background.addColorStop(0, "#53617c");
  background.addColorStop(1, "#303c54");
  ctx.fillStyle = background;
  ctx.fillRect(0, 0, 64, 96);
  for (let y = 9; y < 91; y += 13) {
    ctx.fillStyle = "#253147";
    ctx.fillRect(0, y + 8, 64, 2);
    for (let x = 7; x < 59; x += 13) {
      const type = (x * 19 + y * 17) % 13;
      ctx.fillStyle = type < 4 ? "#d9b58a" : type < 8 ? "#8fadc2" : "#33445f";
      ctx.fillRect(x, y, 7, 7);
      ctx.fillStyle = "#28364d";
      ctx.fillRect(x + 3, y, 1, 7);
    }
  }
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}

function backdropTexture(THREE) {
  const canvas = document.createElement("canvas");
  canvas.width = 4;
  canvas.height = 256;
  const context = canvas.getContext("2d");
  const gradient = context.createLinearGradient(0, 0, 0, 256);
  gradient.addColorStop(0, "#212b45");
  gradient.addColorStop(.31, "#425675");
  gradient.addColorStop(.63, "#8293ae");
  gradient.addColorStop(1, "#8293ae");
  context.fillStyle = gradient;
  context.fillRect(0, 0, 4, 256);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}

function vehicle(THREE, color, van = false) {
  const group = new THREE.Group();
  const paint = new THREE.MeshStandardMaterial({color, metalness:.12, roughness:.51});
  const window = new THREE.MeshStandardMaterial({color:0x213b58, metalness:.28, roughness:.28});
  const trim = new THREE.MeshBasicMaterial({color:0x182130});
  const rear = new THREE.MeshBasicMaterial({color:0xff7680});
  const headlamp = new THREE.MeshBasicMaterial({color:0xe0f7ff});

  function part(w, h, l, x, y, z, material) {
    const mesh = new THREE.Mesh(new THREE.BoxGeometry(w, h, l), material);
    mesh.position.set(x, y, z);
    group.add(mesh);
    return mesh;
  }

  part(.030, .012, .055, 0, .012, 0, paint);
  part(.031, .004, .057, 0, .007, 0, trim);
  if (van) {
    part(.029, .027, .033, 0, .027, -.009, paint);
    part(.024, .010, .015, 0, .021, .017, window);
  } else {
    const cab = part(.024, .013, .028, 0, .023, -.003, window);
    const points = cab.geometry.attributes.position;
    for (let i = 0; i < points.count; i++) {
      if (points.getY(i) > 0) {
        points.setX(i, points.getX(i) * .84);
        points.setZ(i, points.getZ(i) * .70);
      }
    }
    cab.geometry.computeVertexNormals();
    part(.0205, .002, .020, 0, .030, -.003, paint);
  }
  for (const side of [-1, 1]) {
    part(.007, .0035, .001, side * .009, .015, -.028, rear);
    part(.007, .003, .001, side * .009, .015, .028, headlamp);
    for (const axle of [-.017, .017]) {
      const wheel = new THREE.Mesh(new THREE.CylinderGeometry(.0065, .0065, .005, 10), trim);
      wheel.rotation.z = Math.PI / 2;
      wheel.position.set(side*.014, .0068, axle);
      group.add(wheel);
    }
  }
  group.userData.paint = paint;
  group.userData.color = color;
  const shadow = new THREE.Mesh(new THREE.CircleGeometry(.04, 16),
    new THREE.MeshBasicMaterial({color:0x151d27, transparent:true, opacity:.41, depthWrite:false}));
  shadow.rotation.x = -Math.PI / 2;
  shadow.scale.set(.55, 1, 1);
  shadow.position.y = .0055;
  group.add(shadow);
  return group;
}

function distanceToEdge(p, a, b) {
  const dx = b[0] - a[0], dz = b[1] - a[1];
  const square = dx*dx + dz*dz;
  if (!square) return distance(p, a);
  const t = Math.min(1, Math.max(0, ((p[0]-a[0])*dx + (p[1]-a[1])*dz)/square));
  return Math.hypot(p[0]-a[0]-t*dx, p[1]-a[1]-t*dz);
}

export function createThree(host, THREE) {
  const renderer = new THREE.WebGLRenderer({antialias:true, powerPreference:"high-performance"});
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.75));

  const scene = new THREE.Scene();
  const sky = backdropTexture(THREE);
  const facade = facadeTexture(THREE);
  scene.background = sky;
  scene.fog = new THREE.Fog(0x8192ac, .47, 5.9);
  const camera = new THREE.PerspectiveCamera(53, 1, .007, 150);
  const city = new THREE.Group();
  const streetscape = new THREE.Group();
  const roadside = new THREE.Group();
  streetscape.add(roadside);
  city.add(streetscape);
  const daylight = new THREE.Color(0xe6ebf0);
  const ambient = new THREE.HemisphereLight(0xdce7ff, 0x393e57, 2.15);
  scene.add(city, ambient);
  const sun = new THREE.DirectionalLight(0xffe5d5, 1.65);
  sun.position.set(-7, 12, 9);
  scene.add(sun);

  const ground = new THREE.Mesh(new THREE.PlaneGeometry(144,144),new THREE.MeshBasicMaterial({color:0x303548}));
  ground.rotation.x = -Math.PI / 2;
  ground.position.y = -.006;
  scene.add(ground);

  function render() { renderer.render(scene, camera); }

  const observer = new ResizeObserver(() => {
    const {width, height} = host.getBoundingClientRect();
    camera.aspect = width / Math.max(1, height);
    camera.updateProjectionMatrix();
    renderer.setSize(width, height, false);
    if (lastPoint) update(lastPoint, lastProgress);
    else render();
  });
  observer.observe(host);

  function surface(values, color, parent = city, opacity = 1) {
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute("position", new THREE.Float32BufferAttribute(values, 3));
    const material = new THREE.MeshBasicMaterial({color, side:THREE.DoubleSide,
      transparent:opacity < 1, opacity, depthWrite:opacity === 1});
    const mesh = new THREE.Mesh(geometry, material);
    parent.add(mesh);
    return mesh;
  }

  function release(group) {
    const geometries = new Set();
    const materials = new Set();
    group.traverse(item => {
      if (item.geometry) geometries.add(item.geometry);
      if (item.material) materials.add(item.material);
    });
    geometries.forEach(item => item.dispose());
    materials.forEach(item => item.dispose());
  }

  function boxes(geometry, material, placements, parent, colors = null) {
    const instances = new THREE.InstancedMesh(geometry, material, placements.length);
    const item = new THREE.Object3D();
    placements.forEach(([x,y,z,w,h,d,angle], index) => {
      item.position.set(x,y,z);
      item.scale.set(w,h,d);
      item.rotation.y = angle;
      item.updateMatrix();
      instances.setMatrixAt(index, item.matrix);
      if (colors) instances.setColorAt(index, new THREE.Color(colors[index % colors.length]));
    });
    parent.add(instances);
  }

  let line, steps, total, center, extent, ego, fleet, painted, routeMap, targetPin;
  let mode = "traffic", lastPoint, lastProgress;
  const roadMaterials = [];
  const colors = [0x94b3cc,0xa194c0,0xc5b8a0,0x7c9aab,0x8f9eb5];

  function roadSurface(vertices, night, day, group = streetscape, opacity = 1) {
    const mesh = surface(vertices, night, group, opacity);
    roadMaterials.push({material:mesh.material, night, day});
    return mesh;
  }

  function applyTheme() {
    const light = mode === "traffic";
    scene.background = light ? daylight : sky;
    scene.fog.color.set(light ? 0xe6ebf0 : 0x8192ac);
    ground.material.color.set(light ? 0xe0e6ec : 0x303548);
    ambient.color.set(light ? 0xffffff : 0xdce7ff);
    ambient.groundColor.set(light ? 0xa7b0bb : 0x393e57);
    sun.color.set(light ? 0xf5f9ff : 0xffe5d5);
    sun.intensity = light ? 1.15 : 1.65;
    for (const item of roadMaterials) item.material.color.set(light ? item.day : item.night);
    if (!ego) return;
    ego.userData.paint.color.set(light ? 0x304883 : ego.userData.color);
    fleet.forEach((entry,index) => {
      const color = light ? [0x7b8a9d,0xabb6c2,0x909fae][index%3] : entry.car.userData.color;
      entry.car.userData.paint.color.set(color);
    });
  }

  function streetScene(network, route) {
    const small = [], large = [];
    for (const road of network) ribbon(road.line, road.arterial ? .052 : .026, .0005, road.arterial ? large : small);
    roadSurface(small, 0x41495b, 0xc6cfd8, city);
    roadSurface(large, 0x596579, 0xb7c2d0, city);

    const lay = offset => line.map((p,i) => pointAlong(line, steps, steps[i], offset));
    const shoulders = [], asphalt = [], edges = [], lanes = [], crosswalks = [], paint = [], shouldersHighlight = [];
    ribbon(line, .116, .0012, shoulders);
    ribbon(line, HALF_ROAD, .002, asphalt);
    for (const side of [-1,1]) {
      ribbon(lay(side * .097), .0045, .003, edges);
      ribbon(lay(side * .079), .00135, .004, shouldersHighlight);
    }
    for (let at = .02; at < total; at += .060) {
      const end = Math.min(total, at + .027);
      for (const lane of [-.040, 0, .040]) {
        ribbon([pointAlong(line,steps,at,lane),pointAlong(line,steps,end,lane)], .0011, .0042, lanes);
      }
    }

    const turns = routeTurns(route, steps);
    for (const turn of turns) {
      for (const side of [-1, 1]) {
        const at = Math.min(total - .012, Math.max(.014, turn.at + side*.06));
        for (let lane = -.074; lane <= .075; lane += .014) {
          ribbon([pointAlong(line,steps,at,lane),pointAlong(line,steps,at + .017,lane)], .0033, .005, crosswalks);
        }
      }
    }
    const laneCenter = [];
    for (let at = 0; at < total; at += STREET_STEP) laneCenter.push(pointAlong(line,steps,at,DRIVE_LANE));
    laneCenter.push(pointAlong(line,steps,total,DRIVE_LANE));
    ribbon(laneCenter, .0169, .0047, paint);

    roadSurface(shoulders, 0x5b6372, 0xc7d0d9);
    roadSurface(asphalt, 0x384555, 0xd4dce5);
    roadSurface(edges, 0x939ba9, 0x9eacbb);
    roadSurface(shouldersHighlight, 0xcbb4a0, 0xa99569);
    roadSurface(lanes, 0xb3c5d5, 0x899aaf);
    roadSurface(crosswalks, 0xb7c6d4, 0xffffff);
    painted = roadSurface(paint, 0x73fac1, 0x5966ed, streetscape, .74);
    painted.renderOrder = 1;

    const outline = [];
    ribbon(line, .035, .012, outline);
    routeMap = surface(outline, 0xa9f7cc);
    routeMap.material.depthTest = false;
    routeMap.renderOrder = 3;

    const regional = buildings(network).map(([x,z,w,d,h]) => [x,h/2,z,w*1.3,h,d*1.18,0])
      .filter(([x,,z]) => line.every((p,i) => !i || distanceToEdge([x,z],line[i-1],p) > .46));
    if (regional.length) boxes(new THREE.BoxGeometry(1,1,1),
      new THREE.MeshBasicMaterial({map:facade}),regional,roadside,colors);

    const frontage = [], poles = [], lampArms = [], lights = [], trees = [];
    for (let at = .12, index = 0; at < total; at += .255, index++) {
      const [dx,dz] = headingAt(line, steps, at/total, .036);
      const yaw = Math.atan2(dx,dz);
      if (turns.some(turn => Math.abs(at-turn.at)<.14)) continue;
      for (const side of [-1,1]) {
        const [x,z] = pointAlong(line,steps,at,side*.229);
        if (line.some((p,i) => i && distanceToEdge([x,z],line[i-1],p) < .166)) continue;
        const h = .13 + (index*13 + (side+1)*17) % 29 / 66;
        frontage.push([x,h/2,z,.175,h,.10 + (index%5)*.022,yaw]);
        if (index%2 === 0) {
          const [px,pz] = pointAlong(line,steps,at,side*.111);
          const [lx,lz] = pointAlong(line,steps,at,side*.092);
          poles.push([px,.041,pz,.0032,.082,.0032,yaw]);
          lampArms.push([(px+lx)/2,.081,(pz+lz)/2,.024,.003,.005,yaw]);
          lights.push([lx,.081,lz,.010,.004,.007,yaw]);
        } else if (index%4 === 1) {
          const [tx,tz] = pointAlong(line,steps,at,side*.139);
          trees.push([tx,.04,tz,.042,.058,.041,yaw]);
          poles.push([tx,.024,tz,.006,.048,.006,yaw]);
        }
      }
    }
    if (frontage.length) boxes(new THREE.BoxGeometry(1,1,1),new THREE.MeshBasicMaterial({map:facade}),frontage,roadside,colors);
    if (poles.length) boxes(new THREE.BoxGeometry(1,1,1),new THREE.MeshBasicMaterial({color:0x717d8c}),poles,roadside);
    if (lampArms.length) boxes(new THREE.BoxGeometry(1,1,1),new THREE.MeshBasicMaterial({color:0x9ea4ab}),lampArms,roadside);
    if (lights.length) boxes(new THREE.BoxGeometry(1,1,1),new THREE.MeshBasicMaterial({color:0xffecc5}),lights,roadside);
    if (trees.length) boxes(new THREE.IcosahedronGeometry(.7,1),new THREE.MeshStandardMaterial({color:0x516d75}),trees,roadside);
  }

  function placeCar(car, at, lane, backwards = false, anchor = null) {
    const [dx,dz] = headingAt(line, steps, at / total, .045);
    const [x,z] = anchor ?? positionAt(line, steps, at / total);
    car.position.set(x-dz*lane, 0, z+dx*lane);
    car.rotation.y = Math.atan2(dx,dz) + (backwards ? Math.PI : 0);
  }

  function update(point, progress = 0) {
    if (!ego) return;
    lastPoint = point;
    lastProgress = progress;
    const along = total * progress;
    const follow = mode !== "route";
    const light = mode === "traffic";
    const [dx,dz] = headingAt(line, steps, progress, .115);
    let nearby = 0;
    placeCar(ego, along, follow ? DRIVE_LANE : 0, false, point);
    for (const item of fleet) {
      const at = along * item.pace + item.lead;
      const gap = at - along;
      item.car.visible = follow && at >= 0 && at <= total && gap > (light ? -.13 : -.25) && gap < (light ? 1.25 : 3);
      if (item.car.visible) {
        placeCar(item.car, at, item.lane, item.pace < 0);
        nearby++;
      }
    }
    const first = Math.floor(along/STREET_STEP) * 6;
    const windowSize = light ? Math.ceil(1.38/STREET_STEP)*6 : Infinity;
    painted.geometry.setDrawRange(first, Math.min(windowSize, Math.max(0,painted.geometry.attributes.position.count-first)));
    streetscape.visible = follow;
    roadside.visible = mode === "city";
    routeMap.visible = !follow;
    targetPin.visible = !follow;
    if (follow) {
      const [x,,z] = ego.position.toArray();
      const back = light ? .34 : .242;
      const side = light ? 0 : .039;
      camera.position.set(x-dx*back+dz*side,light ? .263 : .157,z-dz*back-dx*side);
      const ahead = light ? .27 : .39;
      camera.lookAt(x+dx*ahead,light ? .017 : .028,z+dz*ahead);
      scene.fog.near = light ? .63 : .48;
      scene.fog.far = light ? 1.92 : 5.9;
      ego.scale.setScalar(1);
    } else {
      const h = Math.max(2.9, extent * Math.max(1.22,1.22/camera.aspect));
      camera.position.set(center[0],h,center[1]+.002);
      camera.lookAt(center[0],0,center[1]);
      scene.fog.near = 35;
      scene.fog.far = 112;
      ego.scale.setScalar(Math.max(2.5, h*2));
    }
    render();
    return nearby;
  }

  return {
    load(next, route) {
      release(city);
      city.clear();
      streetscape.clear();
      roadside.clear();
      streetscape.add(roadside);
      city.add(streetscape);
      roadMaterials.length = 0;
      line = route.line;
      steps = cumulative(line);
      total = steps.at(-1);
      const xs = line.map(p => p[0]), zs = line.map(p => p[1]);
      center = [(Math.min(...xs)+Math.max(...xs))/2,(Math.min(...zs)+Math.max(...zs))/2];
      extent = Math.max(Math.max(...xs)-Math.min(...xs),Math.max(...zs)-Math.min(...zs));
      streetScene(next.roads, route);
      targetPin = new THREE.Mesh(new THREE.SphereGeometry(.065,14,10),
        new THREE.MeshBasicMaterial({color:0xdad2ff,depthTest:false}));
      targetPin.position.set(line.at(-1)[0], .06, line.at(-1)[1]);
      targetPin.renderOrder = 4;
      city.add(targetPin);
      ego = vehicle(THREE,0x46c7af);
      city.add(ego);
      fleet = [
        [.20,.94,.056,0xd9c8ae,true], [.37,.96,DRIVE_LANE,0xb5c9de,false],
        [.48,.91,-.023,0xe4dce5,false], [-.12,1.01,.055,0x99a9bf,false],
        [1.71,1.04,DRIVE_LANE,0x6a7e9e,true], [1.16,-.33,-.055,0xaeabcd,false],
        [2.44,.98,-.024,0xa8bbc9,false],
      ].map(([lead,pace,lane,paint,van]) => {
        const car = vehicle(THREE,paint,van);
        city.add(car);
        return {car,lead,pace,lane};
      });
      applyTheme();
      update(line[0]);
      host.replaceChildren(renderer.domElement);
    },
    update,
    setView(next) {
      mode = next;
      applyTheme();
    },
    dispose() {
      observer.disconnect();
      release(scene);
      sky.dispose();
      facade.dispose();
      renderer.dispose();
      renderer.domElement.remove();
    },
  };
}
