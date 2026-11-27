"""Archive each committed deliverable with its checksum and per-file Git history."""
import argparse
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import zipfile

from pipeline.roads import digest


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


def build(root, archive_file):
    root, archive_file = Path(root).resolve(), Path(archive_file).resolve()
    named = {}
    by_file = (root / "FILE-INDEX.tsv").read_text().splitlines()
    for row in by_file[1:]:
        path, _, description = row.split("\t", 2)
        named[path] = description
    names = git(root, "ls-files", "-z").rstrip("\0").split("\0")
    if set(names) != set(named):
        raise ValueError("Every tracked file needs one inventory description")
    if git(root, "status", "--porcelain"):
        raise ValueError("Commit the release contents before packaging")
    with TemporaryDirectory() as folder:
        bundle = Path(folder) / "BoroughSignal.git.bundle"
        git(root, "bundle", "create", str(bundle), "--all")
        with zipfile.ZipFile(archive_file, "w", zipfile.ZIP_DEFLATED, compresslevel=7) as archive:
            file_paths = {name: root / name for name in names}
            file_paths[bundle.name] = bundle
            checksums = {}
            for name, path in file_paths.items():
                archive.write(path, name)
                checksums[name] = digest(path)
            archive.writestr("assets-checksums.json", json.dumps(checksums, indent=2) + "\n")
    print(f"{archive_file.name}: {len(names)} source files, Git bundle and checksums, {archive_file.stat().st_size:,} bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    build(args.root, args.out)
