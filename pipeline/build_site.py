"""Stage the standalone demo and captioned video for GitHub or GitLab Pages."""
import argparse
from pathlib import Path
import shutil


def build(root, output):
    root, output = Path(root).resolve(), Path(output).resolve()
    if output == root or output in root.parents:
        raise ValueError("Choose a separate website output directory.")
    # Refuse an existing directory so a typo cannot overwrite source files.
    if output.exists():
        raise FileExistsError(f"Choose an unused output directory: {output}")
    files = [
        "BoroughSignal-Demo.html", "watch.html", "LICENSE", "LICENSE-DATA.md",
        "LICENSE-CC-BY-4.0.txt", "web/vendor/LICENSE",
        "media/BoroughSignal-Cover.png", "media/BoroughSignal-Explainer.mp4",
        "media/BoroughSignal-Explainer.vtt",
    ]
    for name in files:
        if not (root / name).is_file():
            raise FileNotFoundError(name)
    html = (root / files[0]).read_text(encoding="utf-8")
    if 'id="inline-demo-data"' not in html:
        raise ValueError("Build the standalone HTML with embedded replay data first.")
    for name in files:
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / name, target)
    shutil.copy2(root / files[0], output / "index.html")
    (output / ".nojekyll").touch()
    print(f"Staged demo, video, captions and notices in {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    build(Path(__file__).resolve().parent.parent, args.out)
