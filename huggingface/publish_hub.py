"""Upload changed files individually using a repository-scoped OIDC credential."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess

from huggingface_hub import HfApi


def publish(folder, repo, kind):
    # hf performs the provider/OIDC exchange. Capture its output; never log tokens.
    expected = ("datasets/" if kind == "dataset" else "") + repo
    if os.environ.get("HF_OIDC_RESOURCE") != expected:
        raise ValueError("HF_OIDC_RESOURCE must match this exact destination repository.")
    token = subprocess.check_output(["hf", "auth", "token"], text=True).strip()
    if not token:
        raise RuntimeError("Trusted Publisher token exchange returned no credential.")
    api = HfApi(token=token)
    remote = {item.rfilename:item for item in api.repo_info(repo, repo_type=kind, files_metadata=True).siblings}
    folder = Path(folder)
    files = sorted(path for path in folder.rglob("*") if path.is_file())
    files.sort(key=lambda path:(path.name == "README.md", path.relative_to(folder).as_posix()))
    count = 0
    for path in files:
        name = path.relative_to(folder).as_posix()
        content = path.read_bytes()
        previous = remote.get(name)
        same = False
        if previous:
            if previous.lfs:
                same = previous.lfs.sha256 == hashlib.sha256(content).hexdigest()
            else:
                blob = b"blob " + str(len(content)).encode() + b"\0" + content
                same = previous.blob_id == hashlib.sha1(blob).hexdigest()
        if same:
            continue
        commit = api.upload_file(path_or_fileobj=content, path_in_repo=name, repo_id=repo, repo_type=kind,
            commit_message=f"Publish {name} from benchmark CI",
            commit_description=f"Update only {name} using the BoroughDrive main-branch Trusted Publisher. Source commit: {os.environ.get('GITHUB_SHA', 'unknown')}. Benchmark outputs record their actual hardware, input revisions and measurements.")
        print(f"Published {repo}/{name}: {commit.oid[:12]}", flush=True)
        count += 1
    print(f"Published {count} changed files to {repo}; unchanged files retained.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--folder", required=True, type=Path)
    cli.add_argument("--repo", required=True)
    cli.add_argument("--repo-type", required=True, choices=["dataset", "model"])
    args = cli.parse_args()
    publish(args.folder, args.repo, args.repo_type)
