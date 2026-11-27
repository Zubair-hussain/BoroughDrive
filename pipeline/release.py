"""Archive each committed deliverable with its checksum and per-file Git history."""
import argparse
import csv
import json
from pathlib import Path, PurePosixPath
import subprocess
from tempfile import TemporaryDirectory
import zipfile

from pipeline.roads import digest


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


def read_index(root, name):
    with (root / name).open(newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def validate_indexes(root, names):
    files = read_index(root, "FILE-INDEX.tsv")
    if len(files) != len(names) or {row["File"] for row in files} != set(names):
        raise ValueError("Every tracked file needs one inventory entry")

    indexed_commits = {}
    for row in files:
        name, ref = row["File"], row["Commit"]
        latest = git(root, "log", "-1", "--format=%H", "--", name)
        if name == "FILE-INDEX.tsv" and ref == "SELF":
            ref = latest
        if not latest.startswith(ref) or not row["Description"]:
            raise ValueError(f"Update the Git reference and description for {name}")
        changed = git(root, "diff-tree", "--root", "--no-commit-id", "--name-only", "-r", latest)
        if changed != name:
            raise ValueError(f"{latest} must change exactly one file: {name}")
        indexed_commits[name] = ref

    directories = {str(parent) for name in names for parent in PurePosixPath(name).parents}
    folders = read_index(root, "DIRECTORY-INDEX.tsv")
    if len(folders) != len(directories) or {row["Directory"] for row in folders} != directories:
        raise ValueError("Every tracked directory needs one directory index entry")
    for row in folders:
        directory = row["Directory"]
        guide = PurePosixPath(directory) / ("README.md" if directory == "." else "DIR.md")
        count = sum(directory == "." or name.startswith(directory + "/") for name in names)
        if (row["Guide"] != str(guide) or indexed_commits.get(str(guide)) != row["Commit"]
                or int(row["Files in subtree"]) != count or not row["Description"]):
            raise ValueError(f"Update the directory guide, count or commit for {directory}")


def build(root, archive_file):
    root, archive_file = Path(root).resolve(), Path(archive_file).resolve()
    if git(root, "status", "--porcelain"):
        raise ValueError("Commit the release contents before packaging")
    names = git(root, "ls-files", "-z").rstrip("\0").split("\0")
    validate_indexes(root, names)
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
