from datetime import date

from rdflib import Dataset, URIRef

from chodiff.cli import main
from chodiff.restore import collect

BASE = "https://linkeddata.cultureelerfgoed.nl/rce/diff-cho/graph/"
PRED = "https://linkeddata.cultureelerfgoed.nl/def/ceo#aantalInstanties"
A, B = "https://ex.org/A", "https://ex.org/B"


def _write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_collect_prefers_best_source_and_strips_brackets(tmp_path):
    # oude CSV-stijl met <...>; de dag ervoor ontbrak toen (alles 0)
    _write(
        tmp_path / "a/diff-cho-2026-09-18_2026-09-17.csv",
        f"item,aantalVandaag,aantalGisteren,verschil\n<{A}>,5,0,5\n",
    )
    _write(
        tmp_path / "b/diff-cho-2026-09-19_2026-09-18.csv",
        f"item,aantalVandaag,aantalGisteren,verschil\n{A},6,5,1\n{B},2,0,2\n",
    )
    snaps = collect(tmp_path, BASE, PRED)
    assert date(2026, 9, 17) not in snaps  # lege kolom wordt genegeerd
    assert snaps[date(2026, 9, 18)].counts == {A: 5}
    assert snaps[date(2026, 9, 18)].label == "dag-CSV (vandaag)"
    assert snaps[date(2026, 9, 19)].counts == {A: 6, B: 2}


def test_collect_week_monday_and_trig(tmp_path):
    header = (
        "item,aantalMa,aantalDi,aantalWo,aantalDo,aantalVr,aantalZa,aantalZo,"
        "diffDi,diffWo,diffDo,diffVr,diffZa,diffZo,totaalVerschil\n"
    )
    _write(
        tmp_path / "diff-cho-week-2026-11-09_2026-11-15.csv",
        header + f"<{A}>,1,1,1,1,1,1,2,0,0,0,0,0,1,1\n",
    )
    _write(tmp_path / "daggraph-2026-11-15.trig", f"<{BASE}2026-11-15> {{ <{A}> <{PRED}> 3 . }}\n")
    snaps = collect(tmp_path, BASE, PRED)
    assert snaps[date(2026, 11, 9)].label == "week-CSV (maandag)"
    assert snaps[date(2026, 11, 15)].counts == {A: 3}  # originele daggraph wint van week-CSV
    assert snaps[date(2026, 11, 15)].label == "originele daggraph"


def test_restore_dry_run_writes_graphs_and_skips_existing(tmp_path, monkeypatch):
    src = tmp_path / "bron"
    _write(
        src / "diff-cho-2026-09-19_2026-09-18.csv",
        f"item,aantalVandaag,aantalGisteren,verschil\n{A},6,5,1\n",
    )
    monkeypatch.setattr("chodiff.cli.list_graphs", lambda client: {BASE + "2026-09-19"})
    out = tmp_path / "out"
    assert main(["restore", str(src), "--dry-run", "--output", str(out)]) == 0

    ds = Dataset()
    ds.parse(out / "herstel-2026-09-18_2026-09-19.trig", format="trig")
    names = {str(g.identifier) for g in ds.graphs() if len(g)}
    assert names == {BASE + "2026-09-18", BASE + "2026-09-19_2026-09-18"}  # 09-19 bestond al
    diff = ds.graph(URIRef(BASE + "2026-09-19_2026-09-18"))
    assert len(diff) == 5
    overview = (out / "herstel-2026-09-18_2026-09-19.csv").read_text(encoding="utf-8")
    assert "bestaat al" in overview
