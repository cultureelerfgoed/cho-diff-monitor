"""Ontbrekende daggraphs: de dag- en weekmonitor draaien door met de beschikbare metingen."""

from datetime import date

from chodiff.cli import main
from chodiff.compare import fill_gaps, previous_measured

BASE = "https://linkeddata.cultureelerfgoed.nl/rce/diff-cho/graph/"
X = "https://linkeddata.cultureelerfgoed.nl/def/ceo#X"


def _patch(monkeypatch, data):
    monkeypatch.setattr(
        "chodiff.cli.fetch_counts",
        lambda client, graphs, predicate: {g: data[g] for g in graphs if g in data},
    )
    monkeypatch.delenv("CHODIFF_MAIL_TO", raising=False)


def test_fill_gaps_forward_and_leading():
    a, b = {X: 1}, {X: 2}
    assert fill_gaps([None, a, None, b, None]) == [a, a, a, b, b]


def test_previous_measured_picks_newest():
    days = [date(2026, 11, 28), date(2026, 11, 27), date(2026, 11, 26)]
    assert previous_measured(days, {date(2026, 11, 26), date(2026, 11, 27)}) == date(2026, 11, 27)
    assert previous_measured(days, set()) is None


def test_compare_falls_back_to_earlier_day(tmp_path, monkeypatch):
    # 28 november ontbreekt (producer niet gedraaid); 27 november is er wel
    _patch(monkeypatch, {f"{BASE}2026-11-29": {X: 15}, f"{BASE}2026-11-27": {X: 10}})
    args = ["compare", "--date", "2026-11-29", "--dry-run", "--output", str(tmp_path)]
    assert main(args) == 0
    csv = (tmp_path / "diff-cho-2026-11-29_2026-11-27.csv").read_text(encoding="utf-8")
    assert f"{X},15,10,5" in csv
    html = (tmp_path / "mail-2026-11-29.html").read_text(encoding="utf-8")
    assert "ontbreekt" in html and "2026-11-27" in html


def test_compare_still_fails_without_today(tmp_path, monkeypatch):
    _patch(monkeypatch, {f"{BASE}2026-11-27": {X: 10}})
    args = ["compare", "--date", "2026-11-29", "--dry-run", "--output", str(tmp_path)]
    assert main(args) == 1
    assert "FOUT in dagmonitor" in (tmp_path / "mail-fout.eml").read_text(encoding="utf-8")


def test_compare_fails_without_any_earlier_day(tmp_path, monkeypatch):
    _patch(monkeypatch, {f"{BASE}2026-11-29": {X: 10}})
    args = ["compare", "--date", "2026-11-29", "--dry-run", "--output", str(tmp_path)]
    assert main(args) == 1


def test_weekly_with_gap(tmp_path, monkeypatch):
    # week 9 t/m 15 november; woensdag 11 november ontbreekt
    data = {f"{BASE}2026-11-{d:02d}": {X: d} for d in (9, 10, 12, 13, 14, 15)}
    _patch(monkeypatch, data)
    args = ["weekly", "--week-of", "2026-11-09", "--dry-run", "--output", str(tmp_path)]
    assert main(args) == 0
    html = (tmp_path / "mail-week-2026-11-09.html").read_text(encoding="utf-8")
    assert "Niet gemeten" in html


def test_weekly_fails_with_single_day(tmp_path, monkeypatch):
    _patch(monkeypatch, {f"{BASE}2026-11-09": {X: 1}})
    args = ["weekly", "--week-of", "2026-11-09", "--dry-run", "--output", str(tmp_path)]
    assert main(args) == 1
