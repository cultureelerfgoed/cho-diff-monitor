from chodiff.cli import main

BASE = "https://linkeddata.cultureelerfgoed.nl/rce/diff-cho/graph/"
X = "https://linkeddata.cultureelerfgoed.nl/def/ceo#X"


def test_monthly_dry_run_with_gaps(tmp_path, monkeypatch):
    # alleen 3, 4 en 30 november gemeten; 31 oktober (beginstand) ontbreekt
    data = {
        f"{BASE}2026-11-03": {X: 10},
        f"{BASE}2026-11-04": {X: 12},
        f"{BASE}2026-11-30": {X: 15},
    }
    monkeypatch.setattr(
        "chodiff.cli.fetch_counts",
        lambda client, graphs, predicate: {g: data[g] for g in graphs if g in data},
    )
    monkeypatch.delenv("CHODIFF_MAIL_TO", raising=False)
    assert main(["monthly", "--month", "2026-11", "--dry-run", "--output", str(tmp_path)]) == 0

    csv_lines = (tmp_path / "diff-cho-maand-2026-11.csv").read_text(encoding="utf-8").splitlines()
    assert csv_lines[1] == f"{X},10,15,5,2"  # begin = 3 nov, twee wijzigingen tussen metingen
    html = (tmp_path / "mail-maand-2026-11.html").read_text(encoding="utf-8")
    assert "de beginstand is die van 3 november 2026" in html
    assert "3 / 30" in html


def test_monthly_fails_without_last_day(tmp_path, monkeypatch):
    monkeypatch.setattr("chodiff.cli.fetch_counts", lambda *a: {f"{BASE}2026-11-03": {X: 1}})
    assert main(["monthly", "--month", "2026-11", "--dry-run", "--output", str(tmp_path)]) == 1
    assert "FOUT in maandmonitor" in (tmp_path / "mail-fout.eml").read_text(encoding="utf-8")
