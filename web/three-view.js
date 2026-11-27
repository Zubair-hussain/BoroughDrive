import {buildings} from "./scene.js";

export function createThree(host, THREE) {
  const renderer = new THREE.WebGLRenderer({antialias:true});
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.setClearColor(0x102631);
  host.replaceChildren(renderer.domElement);

  const scene = new THREE.Scene();
  scene.fog = new THREE.Fog(0x102631, 30, 92);
  const camera = new THREE.PerspectiveCamera(43, 1, .1, 150);
  camera.position.set(13, 20, 29);
  camera.lookAt(0, 0, 0);
  const city = new THREE.Group();
  scene.add(city);
  const grid = new THREE.GridHelper(72, 36, 0x365362, 0x223d49);
  scene.add(grid);
  scene.add(new THREE.HemisphereLight(0xd1e8e7, 0x122630, 2.5));
  const sun = new THREE.DirectionalLight(0xb9ffe7, 2.3);
  sun.position.set(5, 10, -10);
  scene.add(sun);

  function resize() {
    const {width, height} = host.getBoundingClientRect();
    camera.aspect = width / Math.max(1, height);
    camera.updateProjectionMatrix();
    renderer.setSize(width, height, false);
    render();
  }
  const observer = new ResizeObserver(resize);
  observer.observe(host);
  resize();
  function render() { renderer.render(scene, camera); }

  function strip(line, width, elevation) {
    const positions = [];
    for (let i = 1; i < line.length; i++) {
      const [[ax, az], [bx, bz]] = [line[i-1], line[i]];
      const len = Math.hypot(bx-ax, bz-az);
      if (!len) continue;
      const dx = (bz-az) * width / len, dz = (ax-bx) * width / len;
      positions.push(ax+dx,elevation,az+dz, ax-dx,elevation,az-dz, bx+dx,elevation,bz+dz,
                     bx+dx,elevation,bz+dz, ax-dx,elevation,az-dz, bx-dx,elevation,bz-dz);
    }
    return positions;
  }
  function surface(values, color, onTop = false) {
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.Float32BufferAttribute(values, 3));
    const mesh = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({color,side:THREE.DoubleSide,depthTest:!onTop,depthWrite:!onTop}));
    if (onTop) mesh.renderOrder = 2;
    city.add(mesh);
  }
  function reset() {
    for (const item of [...city.children]) {
      item.geometry.dispose();
      item.material.dispose();
      city.remove(item);
    }
  }

  let marker, follow = false;
  return {
    load(next, route) {
      reset();
      const local = [], arterial = [];
      for (const road of next.roads) {
        const vertices = strip(road.line, road.arterial ? .065 : .036, .015);
        (road.arterial ? arterial : local).push(...vertices);
      }
      surface(local, 0x446170);
      surface(arterial, 0x64828b);
      const blocks = buildings(next.roads);
      const skyline = new THREE.InstancedMesh(new THREE.BoxGeometry(1,1,1),
        new THREE.MeshStandardMaterial({color:0x305361, roughness:.84}), blocks.length);
      const block = new THREE.Object3D();
      blocks.forEach(([x,z,w,d,h], index) => {
        block.position.set(x,h/2,z);
        block.scale.set(w*2,h,d*2);
        block.updateMatrix();
        skyline.setMatrixAt(index,block.matrix);
      });
      city.add(skyline);
      surface(strip(route.line,.16,.045),0x347e6c,true);
      surface(strip(route.line,.065,.055),0x99f7c4,true);
      const pin = new THREE.Mesh(new THREE.SphereGeometry(.18,12,8),new THREE.MeshBasicMaterial({color:0xdcffec,depthTest:false,depthWrite:false}));
      pin.position.set(route.line.at(-1)[0], .19, route.line.at(-1)[1]);
      pin.renderOrder = 3;
      city.add(pin);
      marker = new THREE.Mesh(new THREE.SphereGeometry(.26,16,10),new THREE.MeshBasicMaterial({color:0xb6ffd5,depthTest:false,depthWrite:false}));
      marker.renderOrder = 4;
      city.add(marker);
      this.update(route.line[0]);
    },
    update(point) {
      marker.position.set(point[0], .28, point[1]);
      if (follow) {
        camera.position.set(point[0] + 5.5, 7.5, point[1] + 9);
        camera.lookAt(point[0], 0, point[1]);
      } else {
        camera.position.set(13, 20, 29);
        camera.lookAt(0, 0, 0);
      }
      render();
    },
    setFollow(value) { follow = value; },
    dispose() {
      observer.disconnect();
      reset();
      grid.geometry.dispose();
      grid.material.dispose();
      renderer.dispose();
      renderer.domElement.remove();
    }
  };
}
