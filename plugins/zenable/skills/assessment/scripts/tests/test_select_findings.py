"""Unit tests for select_findings.py (zenable check JSON -> selected findings)."""

import json
from pathlib import Path

import pytest
from conftest import load_script

sf = load_script("select_findings")


def _finding(text: str, attribution: dict | None) -> dict:
    return {"text": text, "start_line": 1, "end_line": 2, "influenced_by_requirements": attribution}


def _report() -> dict:
    return {
        "overall_result": "FAIL",
        "files": [
            {
                "path": "a.py",
                "status": "FAIL",
                "checks": [
                    {
                        "name": "ai",
                        "status": "fail",
                        "findings": [
                            _finding("one", {"fam-a": "ver-a"}),
                            _finding("two", {"fam-b": "ver-b"}),
                            _finding("both", {"fam-a": "ver-a", "fam-b": "ver-b"}),
                            _finding("custom rule", None),
                        ],
                    }
                ],
            },
            {"path": "b.py", "status": "PASS", "checks": [{"name": "ai", "status": "pass"}]},
            {"path": "c.py", "status": "PASS", "checks": [{"name": "ai", "status": "error", "findings": []}]},
        ],
        "skipped_checks": [{"path": "d.py", "source": "Zenable AI Review", "reason": "too large"}],
        "errors": ["batch 2 timed out"],
    }


@pytest.mark.unit
@pytest.mark.parametrize("requirement", ["fam-a", "ver-a"])
def test_one_requirement_by_family_or_version(requirement: str) -> None:
    out = sf.select(_report(), [requirement], "r.json")
    assert [f["text"] for f in out["findings"]] == ["one", "both"]
    assert out["findings"][0]["path"] == "a.py"
    assert out["findings"][0]["requirementIds"] == [requirement]
    assert out["summary"] == {
        "findings_in_report": 4,
        "findings_selected": 2,
        "findings_other_requirements": 1,
        "findings_without_requirement": 1,
        "by_requirement": {requirement: 2},
    }


@pytest.mark.unit
def test_subset_counts_a_shared_finding_once_and_keeps_zeros() -> None:
    out = sf.select(_report(), ["fam-a", "fam-b", "fam-c", "fam-a"], "r.json")
    assert [f["text"] for f in out["findings"]] == ["one", "two", "both"]
    assert out["summary"]["by_requirement"] == {"fam-a": 2, "fam-b": 2, "fam-c": 0}


@pytest.mark.unit
def test_unfinished_work_is_reported_even_when_the_file_says_pass() -> None:
    out = sf.select(_report(), ["fam-a"], "r.json")
    assert out["incomplete"] == {
        "unfinished_checks": [{"path": "c.py", "check": "ai", "status": "error"}],
        "skipped_checks": [{"path": "d.py", "source": "Zenable AI Review", "reason": "too large"}],
        "errors": ["batch 2 timed out"],
    }


@pytest.mark.unit
def test_cli_is_reproducible_and_leaves_the_report_alone(tmp_path: Path) -> None:
    report, out = tmp_path / "r.json", tmp_path / "out.json"
    report.write_text(json.dumps(_report()))
    before = report.read_bytes()
    args = ["--report", str(report), "--requirement", "fam-a", "--out", str(out)]
    assert sf.main(args) == 0
    first = out.read_bytes()
    assert sf.main(args) == 0
    assert out.read_bytes() == first
    assert report.read_bytes() == before


@pytest.mark.unit
@pytest.mark.parametrize("content", ["not json", "[]", '{"runs": []}'])
def test_an_unrecognized_report_fails_and_writes_nothing(tmp_path: Path, content: str) -> None:
    report, out = tmp_path / "r.json", tmp_path / "out.json"
    report.write_text(content)
    assert sf.main(["--report", str(report), "--requirement", "x", "--out", str(out)]) == 1
    assert not out.exists()


@pytest.mark.unit
def test_refuses_to_overwrite_the_report(tmp_path: Path) -> None:
    report = tmp_path / "r.json"
    report.write_text(json.dumps(_report()))
    with pytest.raises(SystemExit):
        sf.main(["--report", str(report), "--requirement", "x", "--out", str(report)])
