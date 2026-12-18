import json
from pathlib import Path

import pytest

from processor.engine import analyze
from scoring import level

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


def test_findings_carry_bilingual_explanations():
    from io import BytesIO

    from pypdf import PdfReader

    from backend.report import describe, pdf
    from scoring import WEIGHTS

    data = analyze((root / "04-form.eml").read_bytes(), "eml")
    for en, phrase in [(False, "contraseña"), (True, "password")]:
        labels = describe(data, en)
        assert set(labels["rules"]) == {f["rule_id"] for f in data["findings"]}
        assert phrase in labels["rules"]["PASSWORD_FIELD"].lower()
        body = "".join(
            p.extract_text() for p in PdfReader(BytesIO(pdf(data, en))).pages
        )
        assert phrase in body.lower()
        for code in WEIGHTS:
            assert describe({"findings": [{"rule_id": code}]}, en)["rules"][code]
