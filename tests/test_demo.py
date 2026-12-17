"""Keep the offline walkthrough in step with the sample and workbook."""

import json
from pathlib import Path

import pytest

from working_capital.analysis import analyse, aud
from working_capital.excel import export_excel
from working_capital.ingest import load_monthly

ROOT = Path(__file__).resolve().parents[1]
SCENES = json.loads((ROOT / "scripts/demo_narration.json").read_text())
SAMPLE = ROOT / "data/sample/monthly_balances.csv"


def test_script_matches_sample() -> None:
    assert 7 <= len(SCENES) <= 10
    assert SCENES[0]["action"] == "title"
    assert SCENES[-1]["action"] == "credits"
    captions = {s["id"]: s["caption"] for s in SCENES}
    assert len(captions) == len(SCENES)
    for scene in SCENES:
        assert scene["narration"].strip() and "\n" not in scene["narration"]
        assert len(scene["caption"]) <= 65

    report = analyse(load_monthly(SAMPLE))
    for column in ("DSO", "DIO", "DPO"):
        assert f"{report.metrics[column].iloc[-1]:.0f} days" in captions["days"]
    cycle = report.metrics.CCC
    assert f"{cycle.iloc[-1]:.1f} days" in captions["cycle"]
    assert f"{cycle.mean():.1f}-day" in captions["cycle"]
    assert f"A${report.peg.value / 1e6:.2f} million" in captions["peg"]
    for value in (report.peg.low, report.peg.high):
        assert aud(value) in captions["peg"]
    assert aud(report.peg.adjustment(1_800_000)) in captions["deal"]
    assert report.pattern.NWC.idxmax() == "Nov"
    assert report.pattern.NWC.idxmin() == "Jan"
    assert any("Inventory build" in flag for flag in report.flags)


def test_recorder_cues_and_workbook(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Browser dependencies are optional for the analyser's own test suite.
    pytest.importorskip("playwright.sync_api")
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import capture_screenshots
    import record_demo

    assert record_demo.DEFAULT_VOICE == "en_GB-alba-medium"
    assert all(callable(getattr(record_demo.Walkthrough, s["action"])) for s in SCENES)
    assert record_demo.ass_time(59.999) == "0:01:00.00"
    assert record_demo.ass_time(61.25) == "0:01:01.25"
    report = analyse(load_monthly(SAMPLE))
    path = tmp_path / "working_capital.xlsx"
    path.write_bytes(export_excel(report, float(capture_screenshots.PROPOSAL)))
    html = record_demo.workbook_card(path)
    for label in ("Summary", "Monthly data", "Flags", "Change in seller proceeds"):
        assert label in html
    assert "A$1,800,000" in html and "A$57,678" in html


def test_opening_frame_requires_stable_marker(monkeypatch: pytest.MonkeyPatch) -> None:
    pytest.importorskip("playwright.sync_api")
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import record_demo

    # Ignore startup flashes and wait for three grey frames followed by the card.
    levels = bytes([255, 80, 255, 78, 80, 82, 240])
    monkeypatch.setattr(record_demo.subprocess, "check_output", lambda args: levels)
    assert record_demo.first_title_frame(Path("capture.webm")) == 6
    levels = bytes([255, 80, 81, 255])
    with pytest.raises(RuntimeError, match="marker missing"):
        record_demo.first_title_frame(Path("capture.webm"))
