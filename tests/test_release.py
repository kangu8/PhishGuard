"""Check release artifacts without relying on private workspace files."""

import json
import posixpath
import re
import tomllib
from pathlib import Path

from PIL import Image

from backend.main import EXAMPLES, app
from scoring import VERSION, WEIGHTS

ROOT = Path(__file__).resolve().parents[1]


def test_versions_and_default_api():
    version = tomllib.loads((ROOT / "pyproject.toml").read_text("utf8"))["project"][
        "version"
    ]
    package = json.loads((ROOT / "frontend/package.json").read_bytes())
    lock = json.loads((ROOT / "frontend/package-lock.json").read_bytes())
    spec = app.openapi()
    assert package["version"] == lock["version"] == spec["info"]["version"] == version
    assert package["dependencies"] == lock["packages"][""]["dependencies"]
    assert spec["info"]["title"] == "PhishGuard"
    assert "/api/v1/analyses" in spec["paths"]
    assert "/api/v1/examples/{example}" in spec["paths"]
    assert not any("/auth/" in p or "/users" in p for p in spec["paths"])


def test_documentation_links_and_assets():
    docs = [*ROOT.glob("*.md"), *(ROOT / "docs").rglob("*.md")]
    public = {
        "CHANGELOG.md",
        "README.md",
        "README.en.md",
        "SECURITY.md",
    }
    for doc in docs:
        if doc.parent == ROOT and doc.name not in public:
            continue
        for link in re.findall(r"\]\(([^)#]+)\)", doc.read_text("utf8")):
            if "://" in link:
                continue
            path = posixpath.normpath(
                posixpath.join(doc.parent.relative_to(ROOT).as_posix(), link)
            )
            assert not path.startswith("../")
            current = ROOT
            for part in path.split("/"):
                assert part in {entry.name for entry in current.iterdir()}, (
                    doc.name,
                    link,
                )
                current = current / part
    assets = ROOT / "docs/assets"
    for filename in [
        "upload",
        "detail",
        "upload-en",
        "detail-en",
        "mobile",
        "partial",
        "zoom",
        "wrapped-1440",
        "wrapped-390",
    ]:
        with Image.open(assets / (filename + ".png")) as image:
            assert image.width >= 320
            image.verify()
    with Image.open(assets / "demo.gif") as demo:
        assert demo.n_frames >= 3


def test_examples_and_documented_weights():
    fixture_dir = ROOT / "tests/fixtures/synthetic"
    expected = json.loads((fixture_dir / "expected.json").read_bytes())
    assert expected["ruleset"] == VERSION
    files = {case["file"] for case in expected["cases"]}
    assert len(files) == 7
    assert set(EXAMPLES.values()) < files
    dockerfile = (ROOT / "Dockerfile").read_text("utf8")
    assert set(
        re.findall(r"tests/fixtures/synthetic/([\w-]+\.eml)", dockerfile)
    ) == set(EXAMPLES.values())
    guide = (ROOT / "docs/guide.md").read_text("utf8")
    documented = {
        name: int(points)
        for name, points in re.findall(
            r"^\| ([A-Z_]+) \| (\d+) \|", guide, re.MULTILINE
        )
    }
    assert documented == WEIGHTS
