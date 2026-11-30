# CHO Diff Monitor

[![CI](https://github.com/cultureelerfgoed/cho-diff-monitor/actions/workflows/ci.yml/badge.svg)](https://github.com/cultureelerfgoed/cho-diff-monitor/actions/workflows/ci.yml)
[![Dagelijks](https://github.com/cultureelerfgoed/cho-diff-monitor/actions/workflows/daily.yml/badge.svg)](https://github.com/cultureelerfgoed/cho-diff-monitor/actions/workflows/daily.yml)

De CHO Diff Monitor signaleert veranderingen in de CHO linked data van de
Rijksdienst voor het Cultureel Erfgoed (RCE). Elke dag worden de aantallen
instanties per klasse en per eigenschap vastgelegd. Die stand wordt vergeleken
met de dag ervoor. Het resultaat komt als RDF-graph in TriplyDB, als CSV en als
e-mailrapport. Op maandag volgt een weekoverzicht, op de 1e van de maand een
maandoverzicht.

> **Wat het wel en niet is.** De monitor vergelijkt *tellingen*, geen
> afzonderlijke triples. Wijzigingen waarbij de aantallen gelijk blijven,
> vallen buiten beeld. Er zijn geen drempelwaarden: elk verschil telt.

## Hoe het werkt

```mermaid
flowchart LR
    Q["Opgeslagen query<br/>rce/Query-11-4 v2"] --> P
    subgraph daily["Workflow: CHO diff · dagelijks (07:23 UTC)"]
        P["Producer<br/>valideren + daggraph"] --> M["Dagmonitor<br/>vandaag vs gisteren"]
    end
    P -->|"graph/JJJJ-MM-DD"| T[("rce/diff-cho")]
    M -->|"graph/JJJJ-MM-DD_JJJJ-MM-DD<br/>graph/index"| T
    M --> R["CSV + e-mail<br/>+ run-samenvatting"]
    T --> W["Weekmonitor<br/>(maandag 09:23 UTC)"] --> R2["CSV + e-mail"]
    T --> MM["Maandmonitor<br/>(1e van de maand 09:23 UTC)"] --> R2
    T -.->|"live via SPARQL"| D["Dashboard<br/>(GitHub Pages)"]
```

| Onderdeel | Doet | Uitvoer |
|---|---|---|
| **Producer** | Haalt de tellingen op via de opgeslagen TriplyDB-query, controleert ze en legt ze vast | Daggraph `…/graph/JJJJ-MM-DD` |
| **Dagmonitor** | Vergelijkt vandaag met gisteren, inclusief nieuwe en verdwenen items | Resultaatgraph `…/graph/JJJJ-MM-DD_JJJJ-MM-DD`, indexgraph, CSV, e-mail |
| **Weekmonitor** | Vergelijkt de laatste volledige kalenderweek (ma t/m zo) | CSV, e-mail |
| **Maandmonitor** | Vergelijkt het einde van de vorige kalendermaand met het einde van de maand ervoor | CSV, e-mail |

Producer en dagmonitor zitten in één workflow. De monitor start pas als de
producer klaar is. Alles schrijft naar `rce/diff-cho`; de brondata in
`rce/cho` wordt nooit gewijzigd.

## Dashboard: verloop over tijd

**https://cultureelerfgoed.github.io/cho-diff-monitor/monitor.html**

Een losse pagina ([docs/monitor.html](docs/monitor.html), via GitHub Pages)
die bij het openen alle daggraphs live uit het SPARQL-endpoint haalt. Er is
geen build en geen aparte opslag nodig, dus de pagina loopt altijd gelijk met
`rce/diff-cho`. Je ziet:

- het aantal afwijkingen per dag; klik op een dag voor de wijzigingen van die dag;
- het verloop van één klasse of eigenschap (telling en dagverschil);
- alle items met hun verandering over een dag, een week en een maand;
- dagen zonder meting als grijs streepje.

Filters (periode, klassen/eigenschappen) en de gekozen dag en het gekozen item
staan in de URL, dus een link deelt precies die weergave. De dag-, week- en
maandmail linken hiernaar. Het adres staat in `config.toml` onder `[dashboard]`.

## Workflows

| Workflow | Planning (UTC) | NL winter / zomer |
|---|---|---|
| `CHO diff · dagelijks` ([daily.yml](.github/workflows/daily.yml)) | dagelijks 07:23 | 08:23 / 09:23 |
| `CHO diff · wekelijks` ([weekly.yml](.github/workflows/weekly.yml)) | maandag 09:23 | 10:23 / 11:23 |
| `CHO diff · maandelijks` ([monthly.yml](.github/workflows/monthly.yml)) | 1e van de maand 09:23 | 10:23 / 11:23 |
| `CI` ([ci.yml](.github/workflows/ci.yml)) | bij push en pull request | |
| `Keep-alive` ([keep-alive.yml](.github/workflows/keep-alive.yml)) | 1e en 15e van de maand | |

De cron-tijden zijn UTC. De scripts rekenen zelf met kalenderdagen in
`Europe/Amsterdam`. Een run rond middernacht krijgt dus de juiste Nederlandse
datum.

GitHub garandeert geen starttijd voor geplande runs; bij drukte starten ze
later, soms uren. De tijden staan daarom bewust niet op het hele uur (dan is
het het drukst). De datum van een meting klopt altijd, ook als de run later
start.

### Handmatig starten

**Actions → CHO diff · dagelijks → Run workflow** biedt:

| Invoer | Betekenis |
|---|---|
| Stappen | *producer en monitor*, *alleen producer* of *alleen monitor* |
| Datum | Alleen monitor: welke dag vergelijken met de dag ervoor (leeg = vandaag) |
| Forceren | Bestaande graphs overschrijven |
| Proefdraai | Niets uploaden en geen mail versturen; CSV, TriG en mail komen als artifact |

De weekmonitor heeft *Week van* (een willekeurige dag in de gewenste week) en
*Proefdraai*. De maandmonitor heeft *Maand* (JJJJ-MM) en *Proefdraai*.

### Bestaande graphs

Staat de daggraph of resultaatgraph voor die datum er al (bijvoorbeeld na een
handmatige run), dan wordt hij **niet** opnieuw geüpload. De run geeft dan een
waarschuwing. Overschrijven gebeurt alleen met *Forceren*. Zonder deze controle
zou de TriplyDB CLI een hernoemde kopie naast de bestaande graph zetten.

## Rapportages

**Dagmail** (`DIFF CHO JJJJ-MM-DD · n afwijkingen`)
- Kerncijfers en een tabel met alle afwijkingen, grootste verschil bovenaan.
- Nieuwe of verdwenen items krijgen een label en kleuren het rapport geel.
- Links naar de resultaatgraph en de workflow-run.
- Bijlage: `diff-cho-JJJJ-MM-DD_JJJJ-MM-DD.csv` met alle items
  (`item, aantalVandaag, aantalGisteren, verschil`).

**Weekmail** (`DIFF CHO week JJJJ-MM-DD – JJJJ-MM-DD · …`)
- Alle items die ergens in de week veranderden, met netto verschil en verloop per dag.
- Bijlage: `diff-cho-week-JJJJ-MM-DD_JJJJ-MM-DD.csv` met zeven dagtellingen,
  zes dagverschillen en `totaalVerschil` (zondag min maandag).

**Maandmail** (`DIFF CHO maand JJJJ-MM · …`)
- Alle items die in de maand veranderden: beginstand (laatste dag van de
  vorige maand), eindstand, netto verschil en het aantal dagen met een wijziging.
- Ontbreekt de beginstand, dan telt de eerste gemeten dag van de maand; dagen
  zonder meting worden genoemd. Alleen de laatste dag van de maand is verplicht.
- Bijlage: `diff-cho-maand-JJJJ-MM.csv`
  (`item, aantalBegin, aantalEind, verschil, dagenVeranderd`).

**Foutmail** (`… · FOUT in producer|dagmonitor|weekmonitor|maandmonitor`). Gaat uit bij
elke fout: ontbrekende daggraphs, een SPARQL- of uploadfout, of een ongeldig
producerresultaat. De run faalt daarna zichtbaar in Actions.

Elke run zet bovendien een samenvatting op de run-pagina en bewaart CSV, TriG
en de mail (`.eml` en `.html`) als artifact.

## Controles

De producer stopt, zonder iets te uploaden, als de opgeslagen query:
- geen geldige Turtle of een lege graph oplevert;
- andere eigenschappen dan `ceo:aantalInstanties` of geen gehele getallen bevat;
- precies zoveel tellingen oplevert als de `LIMIT` (500). Het resultaat is dan
  waarschijnlijk afgekapt.

Daarnaast waarschuwt de producer in twee gevallen:
- de opgeslagen query wijkt af van [queries/query-producer.rq](queries/query-producer.rq);
- er is een nieuwere versie van de opgeslagen query dan de versie in `config.toml`.

De dag- en weekmonitor stoppen met een foutmail als een benodigde daggraph
ontbreekt. De maandmonitor stopt alleen als de laatste dag van de maand
ontbreekt; andere ontbrekende dagen meldt hij in het rapport.
Mislukte HTTP-verzoeken naar TriplyDB worden maximaal drie keer herhaald
(alleen bij netwerk- of serverfouten). Verder is er geen automatisch herstel.

## Configuratie

Instellingen staan in [config.toml](config.toml): TriplyDB-account en dataset,
de opgeslagen query, graph-URI's, vocabulaire, tijdzone en mailadressen.

Repositorysecrets (**Settings → Secrets and variables → Actions**):

| Secret | Gebruik |
|---|---|
| `TRIPLYDB_TOKEN` | Upload naar `rce/diff-cho` |
| `GMAIL_USERNAME` | Afzendaccount voor de rapportages |
| `GMAIL_APP_PASSWORD` | App-wachtwoord van dat account |

## Lokaal draaien

```bash
python -m pip install -r requirements-dev.txt
```

Proefdraai van de dagmonitor voor een bepaalde dag. Er wordt niets geüpload en
geen mail verstuurd. Alles komt in `output/`:

```bash
python -m chodiff compare --date 2026-11-16 --dry-run
```

```bash
python -m chodiff weekly --week-of 2026-11-12 --dry-run
```

```bash
python -m chodiff monthly --month 2026-11 --dry-run
```

```bash
python -m chodiff produce --dry-run
```

Tests en lint:

```bash
python -m pytest
```

```bash
ruff check . && ruff format --check .
```

Een echte upload vraagt `TRIPLYDB_TOKEN` en de TriplyDB CLI (`TRIPLYDB_CLI` of
`triplydb` op het `PATH`). Wil je de mail naar jezelf sturen, zet dan
`CHODIFF_MAIL_TO=jij@example.org`.

## Repository

| Pad | Inhoud |
|---|---|
| `chodiff/` | Python-pakket: `cli` (commando's), `compare` (vergelijkingslogica), `sparql`, `rdfout` (graphs), `triply` (upload), `mail`, `report` (CSV), `dates`, `config` |
| `queries/` | `counts.rq` (tellingen per graph, voor dag-, week- en maandmonitor), `query-producer.rq` (kopie van de opgeslagen query) |
| `tests/` | Unit tests (zonder netwerk) |
| `.github/` | Workflows, gedeelde setup-action en Dependabot |
| `docs/` | [Architectuur](docs/architecture.md), [verwerking](docs/flow.md), [graphs](docs/graphs.md), [vocabulaire](docs/vocabulary.md), het dashboard [monitor.html](docs/monitor.html) (GitHub Pages) en het [ontwerpvoorstel voor meer bronnen](docs/ontwerp-meerdere-bronnen.md) |
| `CHANGELOG.md` | [Wijzigingen per versie](CHANGELOG.md) |

## Onderhoud

- Pas je de opgeslagen query aan, werk dan ook `queries/query-producer.rq` en
  `saved_query_version` in `config.toml` bij. De producer waarschuwt zolang ze
  niet overeenkomen.
- Een andere telmethode veroorzaakt verschillen die niet uit de brondata
  komen. Leg zulke wijzigingen vast.
- Dependabot stelt maandelijks updates voor van de GitHub Actions en de
  Python-pakketten. De CI controleert ze.
