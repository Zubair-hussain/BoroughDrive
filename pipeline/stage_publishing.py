"""Prepare separate Kaggle, Hugging Face and portfolio upload folders."""

import argparse
from pathlib import Path
import shutil
from zipfile import ZipFile


def copy(source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)


def stage(root, archive, output):
    root, archive, output = (Path(path).resolve() for path in (root, archive, output))
    if not archive.is_file() or archive.name != "BoroughSignal-Project.zip":
        raise ValueError("Pass the built BoroughSignal-Project.zip so the Kaggle notebook can find it.")
    with ZipFile(archive) as bundle:
        if "FILE-INDEX.tsv" not in bundle.namelist() or bundle.read("FILE-INDEX.tsv") != (root / "FILE-INDEX.tsv").read_bytes():
            raise ValueError("The ZIP and source folder must be from the same release.")
    if output.exists():
        raise FileExistsError(f"Choose an unused output directory: {output}")
    required = {
        "LICENSE", "LICENSE-DATA.md", "LICENSE-CC-BY-4.0.txt",
        "media/BoroughDrive-Thumbnail.png",
        "huggingface/notebook.ipynb",
        "huggingface/benchmarks.json",
        "huggingface/benchmark-table.csv",
        "huggingface/benchmark-results.png",
        "huggingface/benchmark-requirements.txt",
        "docs/HUGGINGFACE.md",
        "kaggle/BoroughSignal-Kaggle.ipynb",
        "kaggle/DATA-CARD.md",
        "huggingface/dataset/README.md",
        "huggingface/model/README.md",
        "huggingface/model/inference.py",
        "docs/DATA-DICTIONARY.md",
        "docs/PORTFOLIO.md",
        "media/BoroughSignal-Cover.png",
        "media/BoroughSignal-Explainer.mp4",
        "media/BoroughSignal-Explainer.srt",
        "BoroughSignal-Demo.html",
        "data/sample/dataset-manifest.json",
        "data/geometry/geometry-manifest.json",
        "data/geometry/roads.geojson",
        "data/geometry/routes.json",
        "data/geometry/visual-roads.geojson",
        "model/eta-model.json",
        "model/metrics.json",
        "model/parity-fixture.json",
    }
    kinds = ("trips", "telemetry")
    shards = {kind: sorted((root / "data" / "sample" / kind).glob("*.parquet")) for kind in kinds}
    missing = sorted(name for name in required if not (root / name).is_file())
    missing.extend(f"data/sample/{kind}/*.parquet" for kind, files in shards.items() if not files)
    if missing:
        raise ValueError(f"Release files are missing: {', '.join(missing)}")
    folders = {
        "Kaggle/Dataset": {
            archive.name: archive,
            "DATA-DICTIONARY.md": root / "docs/DATA-DICTIONARY.md",
        },
        "Kaggle/Notebook": {"BoroughSignal-Kaggle.ipynb": root / "kaggle/BoroughSignal-Kaggle.ipynb"},
        "Kaggle/Listing": {"DATA-CARD.md": root / "kaggle/DATA-CARD.md"},
        "HuggingFace/Dataset": {
            "README.md": root / "huggingface/dataset/README.md",
            "DATA-DICTIONARY.md": root / "docs/DATA-DICTIONARY.md",
            "data/dataset-manifest.json": root / "data/sample/dataset-manifest.json",
            **{f"geometry/{name}": root / "data" / "geometry" / name for name in (
                "geometry-manifest.json", "roads.geojson", "routes.json", "visual-roads.geojson",
            )},
        },
        "HuggingFace/Model": {
            "README.md": root / "huggingface/model/README.md",
            "inference.py": root / "huggingface/model/inference.py",
            **{name: root / "model" / name for name in ("eta-model.json", "metrics.json", "parity-fixture.json")},
        },
        "Portfolio": {
            "PORTFOLIO.md": root / "docs/PORTFOLIO.md",
            "BoroughSignal-Demo.html": root / "BoroughSignal-Demo.html",
            **{name: root / "media" / name for name in (
                "BoroughSignal-Cover.png", "BoroughSignal-Explainer.mp4", "BoroughSignal-Explainer.srt",
            )},
        },
    }
    for kind, files in shards.items():
        for file in files:
            stem = file.stem.removeprefix("part-")
            folders["Kaggle/Dataset"][f"{kind}-{stem}.parquet"] = file
            folders["HuggingFace/Dataset"][f"data/{kind}/{file.name}"] = file
    # Every separately distributed upload keeps the ownership and source terms.
    for folder in ("Kaggle/Dataset", "HuggingFace/Dataset", "HuggingFace/Model", "Portfolio"):
        folders[folder].update({name: root / name for name in (
            "LICENSE", "LICENSE-DATA.md", "LICENSE-CC-BY-4.0.txt",
        )})
        folders[folder]["web/vendor/LICENSE"] = root / "web/vendor/LICENSE"
    for folder in ("HuggingFace/Dataset", "HuggingFace/Model"):
        folders[folder].update({name: root / "huggingface" / name for name in (
            "notebook.ipynb", "benchmarks.json", "benchmark-table.csv",
            "benchmark-results.png", "benchmark-requirements.txt",
        )})
        folders[folder]["assets/tesla-thumbnail.png"] = root / "media/BoroughDrive-Thumbnail.png"
        folders[folder]["PUBLISHING.md"] = root / "docs/HUGGINGFACE.md"
    for folder, files in folders.items():
        for destination, source in files.items():
            copy(source, output / folder / destination)
    captions = output / "Portfolio/BoroughSignal-Explainer.srt"
    vtt_lines = [line.replace(",", ".") if " --> " in line else line for line in captions.read_text().splitlines()]
    captions.with_suffix(".vtt").write_text("WEBVTT\n\n" + "\n".join(vtt_lines) + "\n")
    return 1 + sum(map(len, folders.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    count = stage(args.root, args.archive, args.out)
    print(f"Staged {count} files under {args.out}.")
