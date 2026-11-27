"""Stage both Hub repositories with the executed notebook, results and artwork."""
import argparse
import json
from pathlib import Path
import shutil


def prepare(root, notebook, reports, output):
    root, notebook, reports, output = map(lambda path: Path(path).resolve(), (root, notebook, reports, output))
    if output.exists():
        raise FileExistsError(f"Choose an unused staging directory: {output}")
    measured = json.loads((reports/"benchmarks.json").read_text(encoding="utf-8"))
    if measured.get("status") != "passed" or not measured.get("benchmarks"):
        raise ValueError("Publish only a completed benchmark report with measured results.")
    content = json.loads(notebook.read_text(encoding="utf-8"))
    code = [cell for cell in content["cells"] if cell["cell_type"] == "code"]
    if not code or any(cell.get("execution_count") is None for cell in code):
        raise ValueError("Execute every notebook code cell before publishing.")
    if any(item.get("output_type") == "error" for cell in code for item in cell.get("outputs", [])):
        raise ValueError("Do not publish notebook outputs containing execution errors.")
    shared = {name:root/name for name in ["LICENSE", "LICENSE-DATA.md", "LICENSE-CC-BY-4.0.txt", "web/vendor/LICENSE"]}
    shared.update({
        "assets/tesla-thumbnail.png":root/"media/BoroughDrive-Thumbnail.png",
        "notebook.ipynb":notebook,
        "benchmarks.json":reports/"benchmarks.json",
        "benchmark-table.csv":reports/"benchmark-table.csv",
        "benchmark-results.png":reports/"benchmark-results.png",
        "benchmark-requirements.txt":root/"huggingface/benchmark-requirements.txt",
        "PUBLISHING.md":root/"docs/HUGGINGFACE.md",
    })
    mappings = {"Dataset":dict(shared), "Model":dict(shared)}
    mappings["Dataset"].update({
        "README.md":root/"huggingface/dataset/README.md",
        "DATA-DICTIONARY.md":root/"docs/DATA-DICTIONARY.md",
        "data/dataset-manifest.json":root/"data/sample/dataset-manifest.json",
    })
    for path in (root/"data/sample").rglob("*.parquet"):
        mappings["Dataset"]["data/"+path.relative_to(root/"data/sample").as_posix()] = path
    for path in (root/"data/geometry").iterdir():
        if path.suffix in [".json", ".geojson"]:
            mappings["Dataset"]["geometry/"+path.name] = path
    mappings["Model"].update({
        "README.md":root/"huggingface/model/README.md",
        "inference.py":root/"huggingface/model/inference.py",
        **{name:root/"model"/name for name in ["eta-model.json", "metrics.json", "parity-fixture.json"]},
    })
    for mapping in mappings.values():
        for source in mapping.values():
            if not source.is_file(): raise FileNotFoundError(source)
    for folder, mapping in mappings.items():
        for name, source in mapping.items():
            destination = output/folder/name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
    print(f"Prepared Hub uploads with executed outputs in {output}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--notebook", required=True, type=Path)
    cli.add_argument("--report-dir", required=True, type=Path)
    cli.add_argument("--out", required=True, type=Path)
    args = cli.parse_args()
    prepare(Path(__file__).resolve().parent.parent, args.notebook, args.report_dir, args.out)
