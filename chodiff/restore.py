"""Herstel van daggraphs en resultaatgraphs uit bewaarde workflow-uitvoer.

Bronnen (in volgorde van betrouwbaarheid per datum):

0. ``daggraph-JJJJ-MM-DD.trig``  - de originele daggraph van de producer
1. ``diff-cho-D_P.csv``          - kolom aantalVandaag: volledige stand van D
2. ``diff-cho-week-S_E.csv``     - kolom aantalMa: volledige stand van maandag S
3. ``diff-cho-D_P.csv``          - kolom aantalGisteren: stand van P (alleen items van D)
4. ``diff-cho-week-S_E.csv``     - overige dagkolommen (alleen items die op maandag bestonden)

Per datum wint de bron met het laagste nummer. Kolommen die volledig 0 zijn
(de graph ontbrak toen) worden genegeerd. Resultaatgraphs worden niet uit de
oude bestanden overgenomen maar opnieuw berekend uit de herstelde daggraphs.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from rdflib import Dataset, URIRef

from .sparql import Counts

SOURCE_LABELS = {
    0: "originele daggraph",
    1: "dag-CSV (vandaag)",
    2: "week-CSV (maandag)",
    3: "dag-CSV (gisteren)",
    4: "week-CSV (overige dag)",
}

_DAY_CSV = re.compile(r"^diff-cho-(\d{4}-\d{2}-\d{2})_(\d{4}-\d{2}-\d{2})\.csv$")
_WEEK_CSV = re.compile(r"^diff-cho-week-(\d{4}-\d{2}-\d{2})_(\d{4}-\d{2}-\d{2})\.csv$")
_DAGGRAPH = re.compile(r"^daggraph-(\d{4}-\d{2}-\d{2})\.trig$")
WEEK_COLUMNS = ("aantalMa", "aantalDi", "aantalWo", "aantalDo", "aantalVr", "aantalZa", "aantalZo")


@dataclass(frozen=True)
class Snapshot:
    day: date
    counts: Counts
    rank: int
    source: str  # bestandsnaam

    @property
    def label(self) -> str:
        return SOURCE_LABELS[self.rank]


def _iri(value: str) -> str:
    value = value.strip()
    return value[1:-1] if value.startswith("<") and value.endswith(">") else value


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _offer(found: dict[date, Snapshot], snap: Snapshot) -> None:
    if not snap.counts or not any(snap.counts.values()):
        return  # lege kolom: de graph ontbrak destijds
    current = found.get(snap.day)
    if current is None or snap.rank < current.rank:
        found[snap.day] = snap


def collect(source_dir: Path, graph_base: str, count_predicate: str) -> dict[date, Snapshot]:
    """Zoekt recursief alle bruikbare bestanden en geeft per datum de beste stand."""
    found: dict[date, Snapshot] = {}
    predicate = URIRef(count_predicate)

    for path in sorted(source_dir.rglob("*")):
        if not path.is_file():
            continue
        name = path.name

        if m := _DAGGRAPH.match(name):
            ds = Dataset()
            ds.parse(path, format="trig")
            graph = ds.graph(URIRef(graph_base + m.group(1)))
            counts = {str(s): int(o) for s, _, o in graph.triples((None, predicate, None))}
            _offer(found, Snapshot(date.fromisoformat(m.group(1)), counts, 0, name))

        elif m := _DAY_CSV.match(name):
            rows = _read_csv(path)
            today, previous = (date.fromisoformat(g) for g in m.groups())
            _offer(
                found,
                Snapshot(today, {_iri(r["item"]): int(r["aantalVandaag"]) for r in rows}, 1, name),
            )
            _offer(
                found,
                Snapshot(
                    previous, {_iri(r["item"]): int(r["aantalGisteren"]) for r in rows}, 3, name
                ),
            )

        elif m := _WEEK_CSV.match(name):
            rows = _read_csv(path)
            start = date.fromisoformat(m.group(1))
            for i, column in enumerate(WEEK_COLUMNS):
                counts = {_iri(r["item"]): int(r[column]) for r in rows}
                _offer(found, Snapshot(start + timedelta(days=i), counts, 2 if i == 0 else 4, name))

    # Items met telling 0 bestaan niet in een daggraph (die bevat alleen aanwezige items).
    return {
        d: Snapshot(s.day, {k: v for k, v in s.counts.items() if v}, s.rank, s.source)
        for d, s in found.items()
    }
