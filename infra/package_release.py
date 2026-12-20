"""Package the public Git snapshot, verify the manifest and emit SHA-256."""

import hashlib
import json
import re
import subprocess
import sys
import tomllib
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = {".github", "backend", "docs", "frontend", "infra", "processor", "tests"}
TOP = {
    ".dockerignore",
    ".gitattributes",
    ".gitignore",
    "CHANGELOG.md",
    "Dockerfile",
    "LICENSE",
    "PhishGuard.cmd",
    "README.md",
    "README.en.md",
    "SECURITY.md",
    "compose.yaml",
    "pyproject.toml",
    "scoring.py",
    "uv.lock",
}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def package(out):
    rev = git("rev-parse", "HEAD").decode().strip()

    def read(name):
        return git("show", rev + ":" + name)

    version = tomllib.loads(read("pyproject.toml").decode())["project"]["version"]
    require(re.fullmatch(r"\d+\.\d+\.\d+", version), "Unexpected version")
    require(
        version == json.loads(read("frontend/package.json"))["version"],
        "Version mismatch",
    )
    files = set(
        git("ls-tree", "-r", "--name-only", "-z", rev).decode().rstrip("\0").split("\0")
    )
    for name in files:
        p = PurePosixPath(name)
        require(name in TOP or p.parts[0] in PUBLIC, "Unexpected path")
        require(
            not p.name.startswith(".env")
            and p.suffix.lower()
            not in {".pem", ".key", ".db", ".sqlite", ".sqlite3", ".log"},
            "Private file",
        )
        require(
            ".." not in p.parts and ":" not in name and "\\" not in name, "Unsafe path"
        )
    base = "tests/fixtures/synthetic/"
    fixtures = {
        base + c["file"] for c in json.loads(read(base + "expected.json"))["cases"]
    }
    require(
        fixtures == {f for f in files if f.lower().endswith((".eml", ".msg"))},
        "Fixture mismatch",
    )
    prefix = f"PhishGuard-{version}"
    blob = git("archive", "--format=zip", "--prefix=" + prefix + "/", rev)
    out.mkdir(parents=True, exist_ok=True)
    target = out / (prefix + ".zip")
    sums = out / "SHA256SUMS.txt"
    require(not target.exists() and not sums.exists(), "Use an empty output directory")
    with target.open("xb") as f:
        f.write(blob)
    with zipfile.ZipFile(target) as z:
        require(z.comment.decode() == rev and z.testzip() is None, "Invalid ZIP")
        require(
            {f for f in z.namelist() if not f.endswith("/")}
            == {prefix + "/" + p for p in files},
            "Incomplete ZIP",
        )
        require(
            not any(
                (e.external_attr >> 16) & 0o170000 == 0o120000 for e in z.infolist()
            ),
            "Symbolic link",
        )
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    with sums.open("x", encoding="ascii", newline="\n") as f:
        f.write(f"{digest}  {target.name}\n")
    print(rev, len(files), digest)


if __name__ == "__main__":
    package(Path(sys.argv[1]))
