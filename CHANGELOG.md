# Wijzigingen

## Ongepubliceerd

### Opgelost
- Dag- en weekmonitor faalden als een daggraph ontbrak (bv. na een door GitHub
  overgeslagen geplande run). De dagmonitor vergelijkt nu met de meest recente
  eerdere daggraph (maximaal 14 dagen terug); de weekmonitor houdt voor een niet-
  gemeten dag de stand van de dag ervoor aan. Beide vermelden het gat in het
  rapport. Ontbreekt de graph van vandaag, of is er te weinig gemeten, dan volgt
  nog steeds een foutmail.

## 2.1.0 (november 2026)

### Nieuw
- **Maandmonitor** (`python -m chodiff monthly`, workflow *CHO diff · maandelijks*,
  1e van de maand). Vergelijkt de stand aan het eind van de maand met die aan het
  eind van de vorige maand, met per item het aantal wijzigingen. Alleen de laatste
  dag van de maand is verplicht; ontbrekende dagen worden in het rapport genoemd.
- **Dashboard** [`docs/monitor.html`](docs/monitor.html) via GitHub Pages: afwijkingen
  per dag, het verloop per klasse of eigenschap en een tabel met Δ dag/week/maand.
  Het dashboard leest live uit `rce/diff-cho` en bewaart zelf niets.
- Dag-, week- en maandmail linken naar het dashboard (`[dashboard]` in `config.toml`).

### Gewijzigd
- Geplande runs starten op :23 in plaats van op het hele uur (07:23 en 09:23 UTC),
  op advies van GitHub, om lange startvertragingen te beperken.
- De weekmonitor gebruikt het nieuwe tijdstip 09:23 UTC.

### Data
- Op 23 november 2026 zijn alle daggraphs en resultaat-graphs van vóór die datum
  bewust uit `rce/diff-cho` verwijderd en niet teruggezet. De reeks begint op
  23 november 2026.

## 2.0.0 (november 2026)

Volledige herziening van de oorspronkelijke scripts en workflows.

### Opgeloste fouten
- Dagmonitor: items die verdwenen, vielen weg uit de vergelijking.
- Weekmonitor: items die halverwege de week verschenen, ontbraken in het rapport.
- Dagmonitor controleerde niet of de daggraphs bestonden.
- Herhaalde runs maakten hernoemde dubbele graphs aan (standaard `--mode rename`
  van de TriplyDB CLI); bestaande graphs worden nu overgeslagen of, op verzoek,
  overschreven.
- Datums volgen `Europe/Amsterdam` in plaats van de UTC-klok van de runner.
- Keep-alive hield geplande workflows niet actief; zet ze nu via de API aan.

### Nieuw en verbeterd
- Python-pakket `chodiff` met één commando (`produce`, `compare`, `weekly`),
  instellingen in `config.toml`, unit tests en CI (ruff + pytest).
- Producer en dagmonitor gekoppeld in één workflow; Linux-runners.
- Controle van het producerresultaat vóór de upload (geldig, niet leeg, niet
  afgekapt) en waarschuwing bij afwijking van de opgeslagen query.
- Opgemaakte HTML-mails met platte-tekstversie, label voor nieuwe en verdwenen
  items en links naar de resultaatgraph en de workflow-run; foutmail ook voor
  producer en weekmonitor.
- Samenvatting per run in GitHub Actions; uitvoer als artifact; Dependabot.

## 1.x (januari t/m oktober 2026)

Oorspronkelijke opzet met losse scripts op Windows-runners.
