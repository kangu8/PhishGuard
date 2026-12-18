import json
from pathlib import Path

import pytest

from processor.engine import analyze, level

root = Path(__file__).parent / "fixtures/synthetic"


@pytest.mark.parametrize(
    "case", json.loads((root / "expected.json").read_text())["cases"]
)
def test_a03(case):
    r = analyze((root / case["file"]).read_bytes(), "eml")
    assert r["ruleset"] == json.loads((root / "expected.json").read_text())["ruleset"]
    assert (
        r["score"],
        r["level"],
        sorted(i["rule_id"] for i in r["findings"]),
        r["spf_verified"],
    ) == (case["score"], case["level"], sorted(case["rule_ids"]), False)


def test_a05():
    assert list(map(level, [0, 24, 25, 49, 50, 79, 80, 100])) == [
        "low",
        "low",
        "medium",
        "medium",
        "high",
        "high",
        "critical",
        "critical",
    ]
