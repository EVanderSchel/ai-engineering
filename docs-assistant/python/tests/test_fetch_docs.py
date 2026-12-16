import hashlib
import io
import json
import pathlib
import tarfile

import pytest

import fetch_docs


def make_archive(files: dict[str, bytes]) -> tarfile.TarFile:
    """A .tar.gz in memory, shaped like GitHub's: every path under one top folder."""
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        for name, data in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    buffer.seek(0)  # rewind, so it can be read from the start
    return tarfile.open(fileobj=buffer, mode="r:gz")


def fetched(tmp_path) -> tuple[pathlib.Path, pathlib.Path]:
    """A corpus of one file and a manifest that matches it, as a successful fetch leaves them."""
    target = tmp_path / "fastapi-0.168.1"
    page = target / "docs/en/docs/index.md"
    page.parent.mkdir(parents=True)
    page.write_bytes(b"# FastAPI")

    manifest_path = tmp_path / "corpus" / "manifest.json"
    manifest_path.parent.mkdir()
    manifest_path.write_text(
        json.dumps(
            {
                "commit": "c0ffee",
                "files": [{"path": "docs/en/docs/index.md", "sha256": hashlib.sha256(b"# FastAPI").hexdigest()}],
            }
        ),
        encoding="utf-8",
    )
    return manifest_path, target


def test_a_matching_copy_is_not_fetched_again(tmp_path):
    manifest_path, target = fetched(tmp_path)
    assert fetch_docs.already_fetched(manifest_path, target, "c0ffee") is True


def test_with_no_manifest_it_fetches(tmp_path):
    assert fetch_docs.already_fetched(tmp_path / "missing.json", tmp_path, "c0ffee") is False


def test_a_different_commit_is_fetched(tmp_path):
    manifest_path, target = fetched(tmp_path)
    assert fetch_docs.already_fetched(manifest_path, target, "beef42") is False


def test_a_changed_file_is_fetched_again(tmp_path):
    manifest_path, target = fetched(tmp_path)
    (target / "docs/en/docs/index.md").write_bytes(b"# Edited by hand")
    assert fetch_docs.already_fetched(manifest_path, target, "c0ffee") is False


def test_a_missing_file_is_fetched_again(tmp_path):
    manifest_path, target = fetched(tmp_path)
    (target / "docs/en/docs/index.md").unlink()
    assert fetch_docs.already_fetched(manifest_path, target, "c0ffee") is False


def test_only_the_kept_folders_come_out_without_the_top_folder():
    tar = make_archive(
        {
            "fastapi-abc123/docs/en/docs/tutorial/body.md": b"# Body",
            "fastapi-abc123/docs_src/body/tutorial001.py": b"print()",
            "fastapi-abc123/docs/de/docs/tutorial/body.md": b"# Body (German)",  # a translation: skipped
            "fastapi-abc123/README.md": b"# FastAPI",  # outside KEEP: skipped
        }
    )
    names = sorted(m.name for m in fetch_docs.wanted_members(tar))
    assert names == ["docs/en/docs/tutorial/body.md", "docs_src/body/tutorial001.py"]


def test_the_manifest_counts_files_and_records_their_checksums(tmp_path):
    files = {
        "docs/en/docs/tutorial/body.md": b"# Body",
        "docs_src/body/tutorial001.py": b"print()",
        "docs_src/body/notes.txt": b"not an example",  # counted in files, not in examples
    }
    for name, data in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    manifest = fetch_docs.build_manifest(tmp_path, "fastapi/fastapi", "0.168.1", "abc123")

    assert manifest["counts"] == {"pages": 1, "examples": 1}
    assert [e["path"] for e in manifest["files"]] == sorted(files)  # sorted, forward slashes
    body = next(e for e in manifest["files"] if e["path"].endswith("body.md"))
    assert body["sha256"] == hashlib.sha256(b"# Body").hexdigest()


def test_a_lightweight_tag_points_straight_at_its_commit():
    ref = {"object": {"type": "commit", "sha": "c0ffee"}}
    assert fetch_docs.commit_from_ref(ref, get_tag=None) == "c0ffee"  # get_tag is never needed


def test_an_annotated_tag_is_followed_to_its_commit():
    ref = {"object": {"type": "tag", "sha": "tag1"}}
    tags = {"tag1": {"object": {"type": "commit", "sha": "c0ffee"}}}
    assert fetch_docs.commit_from_ref(ref, tags.__getitem__) == "c0ffee"


def test_an_entry_that_climbs_out_of_the_target_is_refused(tmp_path):
    tar = make_archive({"fastapi-abc123/docs_src/../../escape.py": b"print('pwned')"})
    target = tmp_path / "corpus"

    members = fetch_docs.wanted_members(tar)
    assert [m.name for m in members] == ["docs_src/../../escape.py"]  # the folder filter lets it through...

    with pytest.raises(tarfile.OutsideDestinationError):  # ...and extraction refuses it
        tar.extractall(target, members=members, filter="data")

    assert not (tmp_path / "escape.py").exists()  # nothing was written outside


def test_a_tag_that_points_at_something_other_than_a_commit_is_refused():
    ref = {"object": {"type": "tree", "sha": "t1"}}
    with pytest.raises(ValueError, match="not a commit"):
        fetch_docs.commit_from_ref(ref, get_tag=None)
