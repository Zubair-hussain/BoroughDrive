"""Package the demo, Three.js, and the default routes into a single offline HTML."""
import argparse
import json
from pathlib import Path


def literal(value):
    return json.dumps(value, ensure_ascii=True).replace("<", "\\u003c")


def build(web, output):
    web = Path(web)
    html = (web / "index.html").read_text(encoding="utf-8")
    css = (web / "style.css").read_text(encoding="utf-8")
    data = (web / "demo-data.json").read_text(encoding="utf-8").replace("<", "\\u003c")
    core = (web / "vendor/three.core.min.js").read_text(encoding="utf-8")
    three = (web / "vendor/three.module.min.js").read_text(encoding="utf-8")
    scene = (web / "scene.js").read_text(encoding="utf-8")
    renderer = (web / "three-view.js").read_text(encoding="utf-8")
    app = (web / "app.js").read_text(encoding="utf-8")
    license_content = (web / "vendor/LICENSE").read_text(encoding="utf-8")
    script = f"""
const moduleURL = value => URL.createObjectURL(new Blob([value], {{type:"text/javascript"}}));
const core = moduleURL({literal(core)});
const three = moduleURL({literal(three)}.replaceAll("./three.core.min.js",core));
const scene = moduleURL({literal(scene)});
const renderer = moduleURL({literal(renderer)}.replace("./scene.js",scene));
const app = moduleURL({literal(app)}.replace("./scene.js",scene).replace("./three-view.js",renderer).replace("./vendor/three.module.min.js",three));
import(app);
"""
    html = html.replace('<link rel="stylesheet" href="./style.css">', f"<style>{css}</style>")
    html = html.replace('<script type="module" src="./app.js"></script>',
                        f'<!--\n{license_content}\n-->\n<script id="inline-demo-data" type="application/json">{data}</script>'
                        f'\n<script type="module">{script}</script>')
    html = html.replace('href="./"', 'href="#"')
    Path(output).write_text(html, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--web", default="web")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    build(args.web, args.out)
