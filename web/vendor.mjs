import {copyFileSync, mkdirSync} from "node:fs";
mkdirSync(new URL("./vendor/",import.meta.url),{recursive:true});
for (const name of ["three.module.min.js","three.core.min.js"]) {
  copyFileSync(new URL(`./node_modules/three/build/${name}`,import.meta.url),new URL(`./vendor/${name}`,import.meta.url));
}
copyFileSync(new URL("./node_modules/three/LICENSE",import.meta.url),new URL("./vendor/LICENSE",import.meta.url));
