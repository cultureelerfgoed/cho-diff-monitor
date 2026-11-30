"""Vergelijkingslogica (zuiver, zonder netwerk) voor dag-, week- en maandmonitor."""

from __future__ import annotations

from collections.abc import Container, Sequence
from dataclasses import dataclass
from datetime import date
from itertools import pairwise

from .sparql import Counts


@dataclass(frozen=True)
class DayRow:
    item: str
    today: int
    previous: int

    @property
    def diff(self) -> int:
        return self.today - self.previous

    @property
    def is_new(self) -> bool:
        return self.previous == 0 and self.today != 0

    @property
    def is_gone(self) -> bool:
        return self.today == 0 and self.previous != 0


@dataclass(frozen=True)
class WeekRow:
    item: str
    counts: tuple[int, ...]  # maandag t/m zondag

    @property
    def diffs(self) -> tuple[int, ...]:
        """Verschil t.o.v. de vorige dag, voor dinsdag t/m zondag."""
        return tuple(b - a for a, b in zip(self.counts, self.counts[1:], strict=False))

    @property
    def total(self) -> int:
        """Netto verschil: laatste dag min eerste dag."""
        return self.counts[-1] - self.counts[0]

    @property
    def changed(self) -> bool:
        return any(self.diffs)

    @property
    def is_new(self) -> bool:
        """Op maandag afwezig, op zondag aanwezig."""
        return self.counts[0] == 0 and self.counts[-1] != 0

    @property
    def is_gone(self) -> bool:
        """Op maandag aanwezig, op zondag afwezig."""
        return self.counts[0] != 0 and self.counts[-1] == 0


@dataclass(frozen=True)
class MonthRow:
    item: str
    begin: int
    end: int
    changed_days: int  # dagen waarop de telling veranderde t.o.v. de dag ervoor

    @property
    def diff(self) -> int:
        return self.end - self.begin

    @property
    def changed(self) -> bool:
        return self.diff != 0 or self.changed_days > 0

    @property
    def is_new(self) -> bool:
        return self.begin == 0 and self.end != 0

    @property
    def is_gone(self) -> bool:
        return self.begin != 0 and self.end == 0


def compare_month(series: Sequence[Counts | None]) -> list[MonthRow]:
    """Maandvergelijking.

    `series` is de reeks dagstanden, beginnend met de beginstand (de laatste dag
    van de vorige maand of de eerste gemeten dag) en eindigend met de laatste dag
    van de maand. Ontbrekende dagen zijn None; `changed_days` vergelijkt
    opeenvolgende *metingen*, zodat een verandering over een gat heen als één
    wijziging meetelt. Begin en eind moeten bestaan.
    """
    begin, end = series[0], series[-1]
    if begin is None or end is None:
        raise ValueError("Begin- en eindstand zijn verplicht")
    measured = [day for day in series if day is not None]
    items = set().union(*(day.keys() for day in measured))
    rows = []
    for item in items:
        changed = sum(1 for a, b in pairwise(measured) if a.get(item, 0) != b.get(item, 0))
        rows.append(MonthRow(item, begin.get(item, 0), end.get(item, 0), changed))
    return sorted(rows, key=lambda r: r.item)


def month_deviations(rows: Sequence[MonthRow]) -> list[MonthRow]:
    """Items die in de maand veranderden, grootste netto verschil eerst."""
    return sorted((r for r in rows if r.changed), key=lambda r: (-abs(r.diff), r.item))


def compare_days(today: Counts, previous: Counts) -> list[DayRow]:
    """Alle items uit beide dagen; een ontbrekend item telt als 0.

    Gesorteerd op verschil (aflopend), daarna op item, zoals de CSV altijd was.
    """
    items = today.keys() | previous.keys()
    rows = [DayRow(item, today.get(item, 0), previous.get(item, 0)) for item in items]
    return sorted(rows, key=lambda r: (-r.diff, r.item))


def compare_week(per_day: Sequence[Counts]) -> list[WeekRow]:
    items = set().union(*(day.keys() for day in per_day))
    rows = [WeekRow(item, tuple(day.get(item, 0) for day in per_day)) for item in items]
    return sorted(rows, key=lambda r: r.item)


def fill_gaps(series: Sequence[Counts | None]) -> list[Counts]:
    """Vult niet-gemeten dagen met de dichtstbijzijnde eerdere meting.

    Een gat vooraan krijgt de eerste meting. Zo blijft de weekindeling (ma t/m zo)
    intact en verschijnt een verandering op de dag waarop ze voor het eerst is
    gemeten. Minstens één meting is verplicht.
    """
    measured = [day for day in series if day is not None]
    if not measured:
        raise ValueError("Geen enkele dag gemeten")
    filled: list[Counts] = []
    last = measured[0]
    for day in series:
        last = day if day is not None else last
        filled.append(last)
    return filled


def previous_measured(candidates: Sequence[date], measured: Container[date]) -> date | None:
    """Eerste dag uit `candidates` (nieuwste eerst) die gemeten is."""
    return next((d for d in candidates if d in measured), None)


def deviations(rows: Sequence[DayRow]) -> list[DayRow]:
    """Afwijkingen, grootste absolute verschil eerst."""
    return sorted((r for r in rows if r.diff), key=lambda r: (-abs(r.diff), r.item))


def week_deviations(rows: Sequence[WeekRow]) -> list[WeekRow]:
    """Items die ergens in de week veranderden, grootste netto verschil eerst."""
    changed = [r for r in rows if r.changed]
    return sorted(changed, key=lambda r: (-abs(r.total), r.item))
