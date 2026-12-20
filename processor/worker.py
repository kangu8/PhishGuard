import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

folder = Path(os.getenv("EXCHANGE", "tmp/jobs"))


def process(path):
    out = path.with_suffix(".json")
    try:
        result = subprocess.run(
            [sys.executable, "-m", "processor.worker", path.name],
            timeout=30,
            capture_output=True,
            check=True,
        )
        payload = result.stdout
        if len(payload) > 512000:
            raise ValueError
    except subprocess.TimeoutExpired:
        payload = b'{"error":"timeout"}'
    except (ValueError, subprocess.CalledProcessError):
        payload = b'{"error":"invalid"}'
    temp = path.with_suffix(".part")
    temp.write_bytes(payload)
    if path.exists():
        temp.replace(out)
    else:
        temp.unlink(missing_ok=True)
    path.unlink(missing_ok=True)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        from processor.engine import analyze

        path = folder / sys.argv[1]
        result = dict(
            id=path.stem,
            **analyze(path.read_bytes(), path.suffix[1:], include_preview=True),
        )
        payload = json.dumps(result)
        if len(payload) > 511998:
            result.pop("preview", None)
            payload = json.dumps(result)
        print(payload)
    else:
        while True:
            for path in folder.glob("*"):
                if (
                    re.fullmatch(r"[0-9a-f]{48}\.(eml|msg|pdf|image|url)", path.name)
                    and not path.is_symlink()
                ):
                    try:
                        process(path)
                    except OSError:
                        pass
            time.sleep(0.25)
