"""Downloads FastAPI's docs at one pinned release into data/, and writes corpus/manifest.json.

uv run python src/fetch_docs.py
"""

import datetime as dt
import hashlib
import json
import os
import pathlib
import shutil
import tarfile

import httpx

from paths import DATA_DIR, ROOT

REPO = "fastapi/fastapi"
TAG = "0.168.1"
KEEP = ("docs/en/docs/", "docs_src/")  # folders kept from the archive
API = "https://api.github.com"


def github_headers() -> dict[str, str]:
    headers = {"Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN")  # optional: without one, GitHub allows 60 API calls an hour
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def commit_from_ref(ref: dict, get_tag) -> str:
    """The commit a tag ref points to; get_tag(sha) fetches an annotated tag object."""
    obj = ref["object"]
    while obj["type"] == "tag":  # annotated tag: follow it to what it points at
        obj = get_tag(obj["sha"])["object"]
    if obj["type"] != "commit":
        raise ValueError(f"tag points to a {obj['type']}, not a commit")
    return obj["sha"]


def resolve_commit(repo: str, tag: str) -> str:
    def get_json(url: str) -> dict:
        response = httpx.get(url, headers=github_headers(), timeout=30)
        response.raise_for_status()  # a 404 or 403 stops here, with GitHub's own status and message
        return response.json()

    def get_tag(sha: str) -> dict:
        return get_json(f"{API}/repos/{repo}/git/tags/{sha}")

    ref = get_json(f"{API}/repos/{repo}/git/ref/tags/{tag}")
    return commit_from_ref(ref, get_tag)


def download_archive(repo: str, commit: str, dest: pathlib.Path) -> pathlib.Path:
    dest.mkdir(parents=True, exist_ok=True)
    path = dest / f"{repo.split('/')[1]}-{commit[:12]}.tar.gz"
    url = f"https://codeload.github.com/{repo}/tar.gz/{commit}"
    with httpx.stream("GET", url, follow_redirects=True, timeout=120) as response:
        response.raise_for_status()
        with path.open("wb") as f:
            for chunk in response.iter_bytes():
                f.write(chunk)
    print(f"downloaded {path.name}: {path.stat().st_size / 1_000_000:.1f} MB")
    return path


def wanted_members(tar: tarfile.TarFile) -> list[tarfile.TarInfo]:
    """The files under KEEP, renamed without the archive's top folder (e.g. fastapi-37949d8.../)."""
    kept = []
    for member in tar.getmembers():
        _, _, inside = member.name.partition("/")  # "fastapi-<sha>/docs/en/x.md" -> "docs/en/x.md"
        if member.isfile() and inside.startswith(KEEP):
            kept.append(member.replace(name=inside))  # a copy with the shorter name
    return kept


def build_manifest(root: pathlib.Path, repo: str, tag: str, commit: str) -> dict:
    files = sorted(p for p in root.rglob("*") if p.is_file())
    entries = [
        {
            "path": p.relative_to(root).as_posix(),
            "bytes": p.stat().st_size,
            "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
        }
        for p in files
    ]
    return {
        "repo": repo,
        "tag": tag,
        "commit": commit,
        "fetched_at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
        "counts": {
            "pages": sum(e["path"].startswith("docs/en/docs/") and e["path"].endswith(".md") for e in entries),
            "examples": sum(e["path"].startswith("docs_src/") and e["path"].endswith(".py") for e in entries),
        },
        "files": entries,
    }


def already_fetched(manifest_path: pathlib.Path, target: pathlib.Path, commit: str) -> bool:
    """True when the manifest is for this commit and every file it lists is in target, unchanged."""
    # 1. Is there a manifest at all? (Not on the first run.)
    if not manifest_path.exists():
        return False

    # 2. Is it for the same commit? If the tag now pointed elsewhere, this would differ.
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest["commit"] != commit:
        print(f"the manifest is for {manifest['commit'][:12]}, the tag is now {commit[:12]}: fetching again")
        return False

    # 3. Is every listed file there, with the same contents?
    for entry in manifest["files"]:
        path = target / entry["path"]
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
            print(f"{entry['path']} is missing or changed: fetching again")
            return False
    return True


def main() -> None:
    target = DATA_DIR / f"fastapi-{TAG}"
    manifest_path = ROOT / "corpus" / "manifest.json"
    commit = resolve_commit(REPO, TAG)
    if already_fetched(manifest_path, target, commit):
        print(f"already fetched: {TAG} ({commit[:12]}), every file matches the manifest")
        return
    archive_path = download_archive(REPO, commit, DATA_DIR)
    shutil.rmtree(target, ignore_errors=True)
    with tarfile.open(archive_path) as tar:
        members = wanted_members(tar)
        tar.extractall(path=target, members=members, filter="data")
    manifest = build_manifest(target, REPO, TAG, commit)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    counts = manifest["counts"]
    print(f"{counts['pages']} docs pages and {counts['examples']} examples written to {target}")
    archive_path.unlink()


if __name__ == "__main__":
    main()
