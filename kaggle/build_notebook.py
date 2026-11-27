"""Build the checked-in Kaggle notebook from readable cell source."""
from pathlib import Path
from textwrap import dedent
import json

cells = []


def cell(kind, source):
    entry = {"cell_type": kind, "id": f"borough-{len(cells):02d}", "metadata": {},
             "source": dedent(source).strip().splitlines(keepends=True)}
    if kind == "code":
        entry.update(execution_count=None, outputs=[])
    cells.append(entry)


cell("markdown", """
# BoroughSignal — NYC Fleet Tracking & ETA

Validate the city geometry, synthetic fleet telemetry and trained model. Compare CPU and GPU XGBoost on the same temporal split. The Parquet sample has 6,000 trips and 240,000 GPS-like observations, with 180 routes across NYC's five boroughs. The City of New York provides street geometry. BoroughSignal generates the fleet records.

**Kaggle:** Attach the BoroughSignal release input as a dataset. Select a GPU accelerator for the CUDA comparison. The attached package includes local assets and supports an offline core run. Rust dependency installation needs an available Cargo cache or notebook internet.

**Local:** Open this notebook from the repository or run its code cells from the repository root. The same validation works on the 30 GB build if it is mounted as an input. See the report at the end for visibility into sections that ran or were skipped.
""")
cell("code", """
import hashlib, importlib.util, json, os, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path

ON_KAGGLE = Path("/kaggle/input").is_dir()
WORK = Path("/kaggle/working/boroughsignal") if ON_KAGGLE else Path.cwd() / "work/notebook"
WORK.mkdir(parents=True, exist_ok=True)
INPUT = Path("/kaggle/input")
ROOTS = [Path.cwd(), Path.cwd().parent]
if ON_KAGGLE:
    ROOTS.extend(p.parents[2] for p in INPUT.rglob("geometry-manifest.json"))
ROOT = next((r for r in ROOTS if (r / "pipeline" / "validate.py").is_file()), None)
if ROOT is None and ON_KAGGLE:
    archive = next(iter(INPUT.rglob("BoroughSignal-Project.zip")), None)
    if archive:
        ROOT = WORK / "source"
        ROOT.mkdir(exist_ok=True)
        with zipfile.ZipFile(archive) as packaged:
            for item in packaged.infolist():
                if not (ROOT / item.filename).resolve().is_relative_to(ROOT.resolve()):
                    raise ValueError("Unsafe package path")
            packaged.extractall(ROOT)
if ROOT is None or not (ROOT / "pipeline" / "validate.py").is_file():
    raise FileNotFoundError("Attach the BoroughSignal Kaggle input package, or run from the repo.")
sys.path.insert(0, str(ROOT))

DATA = Path(os.environ.get("BOROUGHSIGNAL_DATA", str(ROOT / "data/sample")))
MAX_TRAIN_ROWS = int(os.environ.get("BOROUGHSIGNAL_MAX_TRAIN_ROWS", "250000"))
REQUIRE_CUDA = os.environ.get("BOROUGHSIGNAL_REQUIRE_CUDA", "0") == "1"
RUN_RUST = os.environ.get("BOROUGHSIGNAL_RUN_RUST", "0") == "1"
results = {}
print("Data directory:", DATA)
print("Notebook output directory:", WORK)
""")
cell("markdown", """
## Verify source files and dataset contents

The release checksum list covers each attached file. Structural checks validate every trip and telemetry shard, all joins and sequence indices, the time split and all portable model fixtures. When pointing to the full-size build expect the shard audit to take longer.
""")
cell("code", """
from pipeline.roads import digest
from pipeline.validate import run as validate

checksum_path = ROOT / "assets-checksums.json"
if checksum_path.is_file():
    expected_files = json.loads(checksum_path.read_text())
    for relative, checksum in expected_files.items():
        assert digest(ROOT / relative) == checksum, relative
    results["package_files"] = {"status": "passed", "verified_files": len(expected_files)}
else:
    results["package_files"] = {"status": "skipped", "reason": "Use the staged archive to verify release checksums"}
results["dataset"] = validate(ROOT, DATA, WORK / "dataset-validation.json")
print(json.dumps(results, indent=2))
""")
cell("markdown", """
## Train and evaluate

Fit the CPU reference and compare identical XGBoost CPU/CUDA fits if CUDA is available. The comparison logs actual fitted devices, hardware and elapsed seconds. The score measures performance on later simulated trips.
""")
cell("code", """
from pipeline.train import run as train

results["reference_cpu"] = train(DATA, WORK / "reference-cpu", max_rows=MAX_TRAIN_ROWS)
nvidia = shutil.which("nvidia-smi")
gpu = subprocess.run([nvidia, "--query-gpu=name,memory.total", "--format=csv,noheader"],
                     capture_output=True, text=True) if nvidia else None
gpu_visible = bool(gpu and gpu.returncode == 0 and gpu.stdout.strip())
results["gpu_hardware"] = gpu.stdout.strip().splitlines() if gpu_visible else []
xgb = importlib.util.find_spec("xgboost") is not None
if xgb:
    results["xgboost_cpu"] = train(DATA, WORK / "xgb-cpu", "xgb-cpu", MAX_TRAIN_ROWS)
else:
    results["xgboost_cpu"] = {"status": "skipped", "reason": "xgboost unavailable"}
if gpu_visible and xgb:
    cuda = train(DATA, WORK / "xgb-cuda", "xgb-cuda", MAX_TRAIN_ROWS)
    results["xgboost_cuda"] = cuda
    results["cpu_to_cuda_ratio"] = round(results["xgboost_cpu"]["wall_s_including_export"] /
                                         max(cuda["wall_s_including_export"], 1e-9), 3)
else:
    results["xgboost_cuda"] = {"status":"skipped", "reason":"Requires a visible NVIDIA GPU and XGBoost"}
print(json.dumps(results, indent=2))
""")
cell("markdown", """
## App and build checks

Node verifies route interpolation and the selectable maps. Rust verifies its portable predictor and distance-based position updates. The desktop and mobile Three.js visual test runs with Playwright and Chromium. Enable the relevant runtime before requesting these optional checks.
""")
cell("code", """
def shell_test(name, args, enabled=True, cwd=ROOT):
    if not enabled or not shutil.which(args[0]):
        results[name] = {"status": "skipped", "reason": "Disabled or runtime unavailable"}
        return
    process = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    results[name] = {"status": "passed" if process.returncode == 0 else "failed",
                     "stdout": process.stdout[-5000:], "stderr": process.stderr[-5000:]}
    print(process.stdout)
    print(process.stderr)

shell_test("node", ["node", "--test", "tests/web.test.mjs"])
if RUN_RUST and shutil.which("cargo"):
    rust_root = WORK / "rust-source"
    for folder in ("tracker", "model"):
        shutil.copytree(ROOT / folder, rust_root / folder, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("target"))
else:
    rust_root = ROOT
shell_test("rust", ["cargo", "test", "--manifest-path", "tracker/Cargo.toml"], RUN_RUST, cwd=rust_root)
shell_test("browser", [sys.executable, "tests/browser.py", "--standalone", "BoroughSignal-Demo.html"],
           os.environ.get("BOROUGHSIGNAL_RUN_BROWSER", "0") == "1")
""")
cell("code", """
report = WORK / "verification.json"
report.write_text(json.dumps(results, indent=2) + "\\n")
print(report)
assert not any(isinstance(entry, dict) and entry.get("status") == "failed" for entry in results.values())
if REQUIRE_CUDA:
    assert results["xgboost_cuda"].get("engine") == "xgb-cuda", "Activate a Kaggle GPU and rerun"
""")
Path(__file__).with_name("BoroughSignal-Kaggle.ipynb").write_text(json.dumps({
    "cells": cells, "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.12"},
    }, "nbformat": 4, "nbformat_minor": 5,
}, indent=1, ensure_ascii=False) + "\n")
