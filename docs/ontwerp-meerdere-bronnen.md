# Ontwerpvoorstel: monitor uitbreiden met thesauri, bibliotheek en afbeeldingen

| | |
|---|---|
| **Status** | Voorstel, nog niet gebouwd |
| **Datum** | 28 november 2026 |
| **Basis** | CHO Diff Monitor 2.1 |

## 1. Doel

De CHO Diff Monitor bewaakt nu één bron: de CHO-gegevens. Dit voorstel breidt de
monitor uit naar vijf bronnen in de LDV. Daarvoor wordt de bestaande opzet
hergebruikt: dagelijkse metingen, vergelijkingen per dag, week en maand, mails
en het dashboard. Voor de drie thesauri komen er ook inhoudelijke
kwaliteitscontroles bij.

De CHO-monitor blijft werken zoals nu. Graphs, mails en dashboardlinks van CHO
veranderen niet.

## 2. Scope

| Bron | Dataset | Wat telt mee | Omvang | Bijgewerkt |
|---|---|---|---:|---|
| **ABR** | `thesauri/archeologischbasisregister` | alleen graph `…/term/id/abr/2/thesaurus` (ABR 2) | 0,30 mln | dagelijks ~03:47 UTC |
| **CHT** | `thesauri/cht` | graph `…/term/id/cht/thesaurus` | 0,48 mln | dagelijks ~03:49 UTC |
| **Referentienetwerk** | `thesauri/referentienetwerk` | graph `…/term/id/rn/2/thesaurus` | 0,38 mln | dagelijks ~03:47 UTC |
| **Bibliotheek** | `rce/bibliotheek` | graphs `books`, `article`, `bib-aut`, `bib-publishers`, `bib-series`, `bib-corpaut`, `bib-thesaurus` | 9,2 mln | niet dagelijks (laatst 24 nov) |
| **Afbeeldingen** | `rce/afbeeldingen` | graphs `photos`, `oat`, `architectural_drawings`, `minuutplans`, `old_prints_and_drawings`, `verzamelplans` | 24,5 mln | niet dagelijks (laatst 22 nov) |

Buiten de scope vallen:
- de oude ABR-versie (`…/abr/thesaurus`);
- de metadatagraphs (`void`, `adms`);
- de **kopieën van CHT en ABR in `rce/bibliotheek`**. Die zouden anders dubbel
  geteld worden en horen bij hun eigen dataset.

## 3. Wat de verkenning liet zien

Gemeten op 28 november 2026 tegen de openbare SPARQL-endpoints.

### Haalbaarheid

| Meting | Resultaat |
|---|---|
| Alle tellingen in één query, thesaurus (CHT) | 1,7 s |
| Alle tellingen in één query, bibliotheek | 32 s |
| Alle tellingen in één query, afbeeldingen | **time-out na ~60 s** |
| Afbeeldingen, per graph: klassen van `photos` | 7 s |
| Afbeeldingen, per graph: eigenschappen van `photos` | 44 s (krap onder de limiet) |
| Afbeeldingen, één eigenschap tellen (grootste) | 7 s |
| Thesauruscontroles (zie § 4.2), per controle | 0,1 – 5 s |

De conclusie: tellen per graph en per soort (klassen of eigenschappen) werkt
voor alle bronnen. Afbeeldingen zit al dicht tegen de tijdslimiet. Daarvoor is
een terugvaloptie nodig: per eigenschap één telling. Die is langzamer, maar
loopt nooit tegen de limiet.

### De thesauruscontroles vinden nu al echte fouten

| Controle | ABR 2 | CHT | Referentienetwerk |
|---|---:|---:|---:|
| Concepten | 13.623 | 29.292 | 22.347 |
| Dubbele voorkeursterm (zelfde tekst, ander concept) | 43 | 10 | **440** |
| ... waarvan ook met hetzelfde bovenliggende begrip | 12 | 4 | **117** |
| Verwijzingen naar de **testomgeving** (`digitaalerfgoed-test.poolparty.biz`) | **501** | **110** | **501** |
| Concepten met meer dan één status | 0 | **69** | 1 |
| Concepten zonder status | 5.934 | 146 | 5.280 |
| Concepten met status *vervallen* | 253 | 1 | 252 |
| Concepten met status *kandidaat* | 76 | 26.328 | 146 |
| Status-URI zonder label of uit de testomgeving | 0 | 10 | 85 |
| Zonder voorkeursterm / zonder Nederlandse voorkeursterm | 0 | 0 | 0 |
| `broader` naar een onbekend concept | 0 | 0 | 0 |
| Wezen (geen `broader`, geen topconcept) | 0 | 0 | 0 |
| Zonder `skos:inScheme` | 0 | 0 | 0 |
| Met `exactMatch` of `closeMatch` | 3.062 | 6.791 | 4.010 |

Opvallend:
- **Verwijzingen naar de testomgeving.** In CHT verwijzen 71 NLP-statistieken,
  8 statussen, 8 bronnen (`hasSource`), 8 `inSubtree`-relaties, 8
  lijstordeningen en 7 bronhouders naar de testomgeving. In ABR en het
  Referentienetwerk staan elk 501 makers (`dct:creator`) uit de testomgeving.
- **Dubbele voorkeurstermen onder hetzelfde bovenliggende begrip.** Dat geldt
  voor 117 termen in het Referentienetwerk (bijvoorbeeld *aardwerk* twee keer
  onder *type aanleg*), 12 in ABR 2 en 4 in CHT. Die zijn vrijwel zeker dubbel.
- **Ongeldige status bij 2 CHT-concepten.** Daar staat als status de eigenschap
  `hasConceptStatus` zelf ingevuld.
- **Status zonder label in het Referentienetwerk.** 85 concepten hebben een
  status-URI zonder label. In CHT betekent dezelfde code *guideterm*.
- **Meerdere statussen in CHT.** 69 concepten hebben meer dan één status.

Deze punten kunnen nu al naar het thesaurusbeheer, los van dit voorstel.

## 4. Wat wordt gemeten

### 4.1 Algemene tellingen (alle bronnen)

Per bron, per graph:
- het aantal instanties per **klasse** (`?s a ?klasse`);
- het aantal keer dat elke **eigenschap** gebruikt wordt.

Dit is dezelfde soort meting als bij CHO, alleen per graph. Daardoor wordt
bijvoorbeeld zichtbaar dat `photos` groeit terwijl `oat` gelijk blijft.

Er is één verschil met CHO: CHO telt via de opgeslagen query ook subklassen mee
(`rdfs:subClassOf*`). Voor de nieuwe bronnen stel ik voor alleen directe types
te tellen. Dat is sneller en hangt niet af van een ontologie.

### 4.2 Thesauruscontroles (alleen ABR, CHT, Referentienetwerk)

Elke controle levert één getal per dag op, en wordt net als de tellingen per
dag, week en maand vergeleken. Het voorstel is de set uit § 3:

1. concepten, totaal en per status (kandidaat, definitief, vervallen, gidsterm, twijfel);
2. concepten zonder status, met meer dan één status, of met een onbekende status;
3. dubbele voorkeurstermen;
4. meer dan één voorkeursterm per taal;
5. concepten zonder (Nederlandse) voorkeursterm;
6. `broader` naar een onbekend concept;
7. wezen;
8. concepten zonder `skos:inScheme`;
9. verwijzingen naar de testomgeving;
10. concepten met een mapping (`exactMatch`, `closeMatch`), als trendcijfer.

De controles 2 t/m 9 zijn **foutcontroles**: elke stijging daarvan wordt in de
mail apart gemarkeerd. Elke controle is een los `.rq`-bestand in
`queries/controles/`. Een controle toevoegen of aanpassen vraagt dan geen
codewijziging.

## 5. Opslag

### Voorstel: één nieuwe dataset `rce/ldv-monitor`

| Graph | Inhoud |
|---|---|
| `…/ldv-monitor/graph/<bron>/JJJJ-MM-DD` | Dagmeting van één bron |
| `…/ldv-monitor/graph/<bron>/JJJJ-MM-DD_JJJJ-MM-DD` | Dagvergelijking |
| `…/ldv-monitor/graph/index` | Verwijzing naar de laatste metingen per bron |

CHO blijft in `rce/diff-cho`, zodat niets breekt. Later kan CHO eventueel mee
naar de nieuwe dataset.

Het alternatief is een eigen diff-dataset per bron (`rce/diff-abr`,
`rce/diff-cht`, …). Dat geeft vijf extra datasets om te beheren en vijf
endpoints voor het dashboard. Ik raad dat af.

### Datamodel

Bij CHO is een telling één triple: `<item> ceo:aantalInstanties n`. Bij de
nieuwe bronnen werkt dat niet. Dezelfde klasse kan in meerdere graphs
voorkomen, en een controle is geen klasse of eigenschap. Elke telling wordt
daarom een eigen knoop in het bestaande `diff:`-vocabulaire:

```turtle
<…/graph/afbeeldingen/2026-12-01> {
  <…/meting/afbeeldingen/2026-12-01/a3f9…>
      a diff:Telling ;
      diff:graph   <https://linkeddata.cultureelerfgoed.nl/rce/afbeeldingen/graphs/photos> ;
      diff:soort   diff:Klasse ;                 # of diff:Eigenschap, diff:Controle
      diff:onderwerp <https://schema.org/Photograph> ;
      diff:aantal  1234567 .
}
```

Zo blijft het vocabulaire van de bron buiten de meetdata. Dat is hetzelfde
uitgangspunt als bij CHO: "geen hergebruik van bronvocabularia". De
vergelijkingscode gebruikt (graph, soort, onderwerp) als sleutel in plaats van
één item-IRI. De rest van de logica, inclusief nieuwe en verdwenen items,
blijft gelijk.

## 6. Uitvoering

- **Planning:** de bestaande dagelijkse workflow krijgt een job per bron, na
  de CHO-producer. De thesauri zijn om ~03:50 UTC bijgewerkt, dus 07:23 UTC is ruim
  laat genoeg.
- **Query's:** per bron, per graph en per soort een aparte query. Geeft een
  query een time-out, dan valt de producer terug op één telling per
  eigenschap. De lijst eigenschappen komt dan uit de meting van gisteren. De
  thesauruscontroles draaien als losse query's.
- **Controle:** dezelfde regels als bij CHO. Een lege of ongeldige meting
  wordt niet opgeslagen, bestaande graphs worden niet overschreven (behalve
  met *Forceren*), en elke fout geeft een foutmail.
- **Bronnen los van elkaar:** een fout bij afbeeldingen houdt de thesauri niet
  tegen. Elke bron is een eigen job.
- **Configuratie:** de bronnen staan in `config.toml`:

```toml
[[bron]]
id = "cht"
naam = "Cultuurhistorische Thesaurus"
dataset = "thesauri/cht"
graphs = ["https://data.cultureelerfgoed.nl/term/id/cht/thesaurus"]
controles = "thesaurus"      # map queries/controles/thesaurus/
mail_to = ["thesauri@cultureelerfgoed.nl"]
```

## 7. Rapportage

- **Mail:** één gezamenlijke dagmail voor de nieuwe bronnen,
  `DIFF LDV JJJJ-MM-DD · …`, met een korte sectie per bron. Alleen bronnen met
  afwijkingen worden uitgeklapt. Een stijging bij een foutcontrole komt bovenaan,
  geel gemarkeerd. Week- en maandmails werken op dezelfde manier.
- **CHO:** de CHO-mail blijft apart, zodat bestaande mailfilters en ontvangers
  blijven werken.
- **Ontvangers per bron:** zijn optioneel. Zo kan de bibliotheek een eigen mail
  krijgen als dat gewenst is.
- **Dashboard:** krijgt een bronkeuze bovenaan (CHO, ABR, CHT,
  Referentienetwerk, Bibliotheek, Afbeeldingen) en per bron een filter op graph.
  Bij de thesauri komt een tabblad *Controles* met de foutcontroles en hun
  verloop. Het dashboard blijft live lezen en bewaart zelf niets.

## 8. Fasering

| Fase | Inhoud | Waarom deze volgorde |
|---|---|---|
| 1 | Generieke bronnen en datamodel, plus de drie thesauri met controles | Klein, snel, en levert direct de meeste waarde op (zie § 3) |
| 2 | Bibliotheek | Middelgroot, één query per graph volstaat |
| 3 | Afbeeldingen | Vraagt de terugvaloptie per eigenschap |
| 4 | Dashboard: bronkeuze en tabblad Controles | Kan na fase 1 al deels |

Ruwe inschatting: fase 1 ongeveer 2 dagen, fasen 2 en 3 samen 1 dag, fase 4
1 dag. Daarbij hoort hetzelfde niveau van tests en documentatie als nu.

## 9. Openstaande beslissingen

1. **Opslag:** één nieuwe dataset `rce/ldv-monitor` (voorstel) of een dataset
   per bron? En wie maakt de dataset aan, met welk token?
2. **Mail:** één gezamenlijke mail voor de nieuwe bronnen (voorstel), of per
   bron een eigen mail? En wie ontvangt de bibliotheek- en afbeeldingenmail?
3. **Thesauruscontroles:** klopt de set in § 4.2? Moeten *kandidaat*-concepten
   (26.328 in CHT) als aandachtspunt gelden, of zijn ze normaal?
4. **Subklassen:** voor de nieuwe bronnen alleen directe types tellen
   (voorstel), of net als CHO subklassen meetellen?
5. **Bevindingen uit § 3:** gaan die nu al naar het thesaurusbeheer, of pas als
   de monitor draait?

## 10. Risico's

| Risico | Gevolg | Maatregel |
|---|---|---|
| Afbeeldingen groeit verder | Query's lopen tegen de tijdslimiet van ~60 s | Telling per eigenschap als terugvaloptie; doorlooptijd per run in de samenvatting |
| Bronnen worden onregelmatig bijgewerkt | Veel dagen zonder verschil | Geen probleem; de mail zegt dan "geen afwijkingen" |
| Een nieuwe foutcontrole geeft veel meldingen | Ruis in de mail | Controles eerst een week alleen in het dashboard tonen, daarna in de mail |
| Bronnen hergebruiken graph-namen (zoals de CHT-kopie in bibliotheek) | Dubbel tellen | Per bron een expliciete lijst graphs in `config.toml`; nooit "alle graphs" |
