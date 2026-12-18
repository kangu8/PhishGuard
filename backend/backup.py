"""Consistent, offline-friendly copy to a new local file."""

import sqlite3
import sys
from contextlib import closing
from pathlib import Path


def copy(source: Path, target: Path):
    if not source.is_file():
        raise FileNotFoundError
    with target.open("xb"):
        pass
    with (
        closing(sqlite3.connect(source)) as src,
        closing(sqlite3.connect(target)) as dst,
    ):
        src.backup(dst)
        if dst.execute("pragma integrity_check").fetchone() != ("ok",):
            raise ValueError("integrity")
        with dst:
            dst.execute("delete from sessions")
            dst.execute("delete from setup")
            dst.execute(
                """update jobs set status='failed',result='{"error":"interrupted"}' where status in ('queued','running')"""
            )


if __name__ == "__main__":
    copy(Path(sys.argv[1]), Path(sys.argv[2]))
