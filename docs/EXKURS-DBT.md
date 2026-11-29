# Exkurs: dbt

Hintergrund zu dbt. Es kommt in [Lektion 2](LEKTION-2.md) dazu und bleibt bis Lektion 5. Die
Abschnitte bis und mit "Was dbt daraus macht" genügen für Lektion 2. Der Rest ist zum
Nachschlagen, wenn ein Begriff in einer späteren Lektion auftaucht. Vier dieser Abschnitte
erweitern das Beispiel um je ein Stück.

## Wozu

Aus Rohdaten wird eine Antwort, indem man Tabellen aus Tabellen baut. Jede dieser Tabellen
ist das Ergebnis einer Abfrage. Ohne ein Programm dafür ist das ein Ordner mit SQL-Dateien,
und jemand muss wissen, wie man sie benutzt.

| Aufgabe | Ohne dbt | Mit dbt |
|---|---|---|
| eine Tabelle aus einer Abfrage bauen | `CREATE OR REPLACE TABLE ... AS SELECT ...`, von Hand geschrieben | Du schreibst die Abfrage. Den Befehl darum herum ergänzt dbt. |
| die Reihenfolge einhalten | Dateien nummerieren und sich daran halten | dbt liest die Reihenfolge aus den Verweisen zwischen den Dateien. |
| die Daten prüfen | eigene Abfragen, die jemand ausführen und ansehen muss | Tests, die bei jedem Durchlauf mitlaufen |
| ein Fehler in den Daten | landet im Ergebnis | hält alles auf, was auf der fehlerhaften Tabelle aufbaut |
| dieselbe Transformation an einem anderen Ort | Tabellennamen in jeder Datei anpassen | eine Einstellung ändern |

dbt steht für data build tool. Es ist ein weit verbreitetes Programm für die Transformation
in einem Data Warehouse.

## Die Idee

- **Die Transformation besteht aus dbt-Modellen.** Jedes dbt-Modell hat einen Namen und
  beschreibt genau ein Ergebnis, im Kurs immer eine Tabelle.
- **Ein dbt-Modell nennt, woraus es liest.** Mit `ref()` verweist es auf ein anderes
  dbt-Modell, mit `source()` auf eine Rohtabelle. Aus diesen Verweisen entsteht ein Graph,
  und dbt baut die Tabellen in der Reihenfolge dieses Graphen.
- **Zu einem dbt-Modell gehören Tests.** Ein Test ist eine Behauptung über das Ergebnis, zum
  Beispiel "diese Spalte ist eindeutig". Scheitert er, baut dbt nicht, was darauf aufbaut.
- **dbt rechnet nicht selbst.** Es schickt SQL an die Datenbank, im Kurs BigQuery. Dort
  entstehen die Tabellen, und dort laufen die Tests. dbt holt auch keine Daten aus anderen
  Systemen: Die Rohtabellen müssen schon in der Datenbank liegen.

## Was ein dbt-Modell ist

Die SQL-Datei mit dem `SELECT` ist der sichtbarste Teil eines dbt-Modells. Zum dbt-Modell
gehören vier Teile:

| Teil | Wo er steht | Was er festlegt |
|---|---|---|
| die Abfrage | `models/.../NAME.sql` | welche Zeilen und Spalten das Ergebnis hat. Die Datei ist eine Vorlage: Ausdrücke in `{{ }}` ersetzt dbt, bevor es SQL an die Datenbank schickt. |
| die Konfiguration | in der SQL-Datei oder in `dbt_project.yml` | was in der Datenbank entsteht: eine Tabelle, eine View oder eine Tabelle, die nur ergänzt wird, und in welchem Dataset |
| die Eigenschaften | `schema.yml` | die Beschreibung, die Spalten und die Tests, die das Ergebnis bestehen muss |
| die Abhängigkeiten | ergeben sich aus `ref()` und `source()` | wann das dbt-Modell an der Reihe ist. Scheitert davor etwas, wird es nicht gebaut. |

Der Name der Datei ist der Name des dbt-Modells und der Tabelle. Wer nur die SQL-Datei
liest, sieht darum nicht, ob eine Tabelle oder eine View entsteht, wo sie liegt und was sie
erfüllen muss.

## Ein Beispiel

Eine verkleinerte Fassung dessen, was in Lektion 2 entsteht: zwei dbt-Modelle auf der
Rohtabelle `raw.trips`, die hier fünf Fahrten auf zwei Linien enthält.

```mermaid
flowchart LR
  R["raw.trips<br/>Rohtabelle, 5 Zeilen"]
  S["stg_trips<br/>Tests auf trip_id: unique, not_null"]
  M["trips_per_route<br/>2 Zeilen"]
  R --> S --> M
```

Die Abfrage von `stg_trips`, in `models/stg_trips.sql`. Sie wählt die Spalten aus, die
gebraucht werden:

```sql
select
    trip_id,
    route_id
from {{ source('raw', 'trips') }}
```

Die Abfrage von `trips_per_route`, in `models/trips_per_route.sql`. Sie zählt die Fahrten
pro Linie. Aus der Zeile mit `ref()` entsteht die Abhängigkeit von `stg_trips`:

```sql
select
    route_id,
    count(*) as n_trips
from {{ ref('stg_trips') }}
group by route_id
```

Die Konfiguration, ein Ausschnitt aus `dbt_project.yml`. Aus jedem dbt-Modell wird eine
Tabelle:

```yaml
models:
  exkurs:
    +materialized: table
```

Die Eigenschaften, in `models/schema.yml`: die Rohtabelle als Source und zwei Tests auf
`stg_trips`:

```yaml
sources:
  - name: raw
    tables:
      - name: trips

models:
  - name: stg_trips
    columns:
      - name: trip_id
        data_tests:
          - unique
          - not_null
```

## Was dbt daraus macht

Der Befehl `dbt build` geht für das ganze dbt-Projekt vier Schritte durch:

| Schritt | Was dbt tut | Im Beispiel |
|---|---|---|
| lesen | liest alle Dateien und bildet den Graphen | `raw.trips`, dann `stg_trips`, dann `trips_per_route` |
| übersetzen | ersetzt die Ausdrücke in `{{ }}` | Aus `{{ ref('stg_trips') }}` wird der volle Name der Tabelle. |
| bauen | setzt um die Abfrage den Befehl, der die Tabelle anlegt, und schickt ihn an die Datenbank | in BigQuery `CREATE OR REPLACE TABLE ... AS`, gefolgt von der Abfrage |
| prüfen | schickt für jeden Test eine Abfrage, die nach Gegenbeispielen sucht | Findet die Abfrage eine Zeile, ist der Test gescheitert. |

Die übersetzte Abfrage von `trips_per_route`, aus einem Probelauf mit dbt 1.12 und DuckDB.
In BigQuery stehen an dieser Stelle Google-Cloud-Projekt, Dataset und Tabelle:

```sql
select
    route_id,
    count(*) as n_trips
from "exkurs"."main"."stg_trips"
group by route_id
```

Der Test `unique` auf `trip_id`, von dbt in SQL übersetzt, ohne Leerzeilen. Die Abfrage
liefert jede `trip_id`, die mehr als einmal vorkommt:

```sql
select
    trip_id as unique_field,
    count(*) as n_records
from "exkurs"."main"."stg_trips"
where trip_id is not null
group by trip_id
having count(*) > 1
```

Die Ausgabe von `dbt build`, gekürzt. Auf jedes dbt-Modell folgen seine Tests, erst danach
kommt das nächste:

```
1 of 4 OK created sql table model main.stg_trips ............................... [OK in 0.10s]
2 of 4 PASS not_null_stg_trips_trip_id ......................................... [PASS in 0.04s]
3 of 4 PASS unique_stg_trips_trip_id ........................................... [PASS in 0.02s]
4 of 4 OK created sql table model main.trips_per_route ......................... [OK in 0.03s]
Done. PASS=4 WARN=0 ERROR=0 SKIP=0 NO-OP=0 REUSED=0 TOTAL=4
```

Steht dieselbe `trip_id` zweimal in den Rohdaten, scheitert der Test `unique`, und dbt baut
die Tabelle dahinter nicht:

```
3 of 4 FAIL 1 unique_stg_trips_trip_id ......................................... [FAIL 1 in 0.03s]
4 of 4 SKIP relation main.trips_per_route ...................................... [SKIP]
Done. PASS=2 WARN=0 ERROR=1 SKIP=1 NO-OP=0 REUSED=0 TOTAL=4
```

Die Tabelle `trips_per_route` behält ihren letzten guten Stand, und dbt endet mit einem
Fehler. Auf dieses Verhalten verlässt sich die Pipeline im Kurs: Ein Fehler in den Rohdaten
erreicht den Mart nicht, und der Job scheitert sichtbar.

## Materialisierung

Die Materialisierung legt fest, was aus einem dbt-Modell in der Datenbank entsteht. Die
Abfrage bleibt dieselbe.

| Materialisierung | Was entsteht | Wofür | Im Kurs |
|---|---|---|---|
| `view` | eine View. Die Abfrage läuft bei jedem Lesen. | kleine Abfragen. Der Standard von dbt. | nicht benutzt |
| `table` | eine Tabelle, bei jedem Durchlauf ganz ersetzt | Ergebnisse, die oft gelesen werden und sich günstig neu bauen lassen | alle dbt-Modelle aus Lektion 2 |
| `incremental` | eine Tabelle, die bei jedem Durchlauf nur um neue Zeilen ergänzt wird | wenn das Neubauen teuer ist | `int_alerts_extracted` in Lektion 3: Das Sprachmodell liest jede Meldung nur einmal. |
| `ephemeral` | nichts. dbt setzt die Abfrage in jedes dbt-Modell ein, das sie benutzt. | Zwischenschritte, die niemand abfragt | nicht benutzt |

**Im Beispiel** wird `stg_trips` inkrementell. Die erste Zeile ist Konfiguration in der
SQL-Datei. Sie geht der Einstellung in `dbt_project.yml` vor:

```sql
{{ config(materialized='incremental') }}

select
    trip_id,
    route_id
from {{ source('raw', 'trips') }}
{% if is_incremental() %}
where trip_id not in (select trip_id from {{ this }})
{% endif %}
```

`{{ this }}` steht für die Tabelle, die das dbt-Modell selbst baut. Den Teil zwischen
`{% if %}` und `{% endif %}` lässt dbt weg, solange es diese Tabelle noch nicht gibt. Dann
kommt in den Rohdaten eine sechste Fahrt dazu, auf einer neuen Linie `r3`. Die übersetzte
Abfrage im nächsten Durchlauf, ohne Leerzeilen:

```sql
select
    trip_id,
    route_id
from "exkurs"."raw"."trips"
where trip_id not in (select trip_id from "exkurs"."main"."stg_trips")
```

Die Abfrage liefert nur die neue Fahrt, und `stg_trips` hat danach sechs Zeilen. Nach
demselben Muster geht in Lektion 3 eine Meldung, die schon ausgewertet ist, nicht noch einmal
an das Sprachmodell.

## Schichten

Ein dbt-Projekt ordnet seine dbt-Modelle in Schichten. Jede Schicht hat eine Aufgabe, und
ein dbt-Modell liest in der Regel aus seiner eigenen oder aus einer früheren Schicht. Im
Kurs ist jede Schicht ein Dataset in BigQuery.

| Schicht | Aufgabe | Name beginnt mit | Im Kurs |
|---|---|---|---|
| Staging | eine Rohtabelle aufräumen: Spalten auswählen, Typen setzen, filtern | `stg_` | `stg_trips`: nur die Fahrten der Verkehrsbetriebe Luzern, mit Typen |
| Intermediate | Zwischenschritte mit Fachlogik | `int_` | `int_service_dates`: Aus den Regeln des Kalenders werden einzelne Tage. |
| Marts | die Tabellen, die jemand abfragt | einem sprechenden Namen | `trips_per_route_day`: Fahrten pro Linie und Tag |

Der Nutzen zeigt sich bei einem Fehler: Ein falscher Typ fällt im Staging auf, eine falsche
Regel im Intermediate, und der Mart bleibt eine kurze, lesbare Abfrage.

**Im Beispiel** kommt jedes dbt-Modell in den Ordner seiner Schicht, `models/staging/` und
`models/marts/`. In `dbt_project.yml` bekommt jeder Ordner ein Schema. In BigQuery ist das
Schema das Dataset:

```yaml
models:
  exkurs:
    +materialized: table
    staging:
      +schema: staging
    marts:
      +schema: marts
```

dbt hängt diesen Namen an das Schema aus dem Profil an, im Probelauf `main`:

```
1 of 4 OK created sql incremental model main_staging.stg_trips ................. [OK in 0.13s]
4 of 4 OK created sql table model main_marts.trips_per_route ................... [OK in 0.06s]
```

Ein Makro mit dem festen Namen `generate_schema_name` ersetzt diese Regel. Mit der Datei
`macros/generate_schema_name.sql` gilt der Name aus `dbt_project.yml` allein:

```sql
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}
        {{ target.schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
```

Derselbe Befehl danach:

```
1 of 4 OK created sql incremental model staging.stg_trips ...................... [OK in 0.11s]
4 of 4 OK created sql table model marts.trips_per_route ........................ [OK in 0.05s]
```

Darum hat auch das dbt-Projekt im Kurs ein Makro mit diesem Namen. Die Tabellen in
`main_staging` und `main_marts` bleiben stehen: dbt löscht keine Tabelle, auch nicht die
eines dbt-Modells, das es an diesem Ort nicht mehr gibt.

## Tests

| Art | Wo sie steht | Was du schreibst | Im Kurs |
|---|---|---|---|
| eingebauter Test (englisch generic test) | `schema.yml`, bei einer Spalte | einen von vier Namen: `unique`, `not_null`, `accepted_values`, `relationships` | `trip_id` ist eindeutig und nie leer. Jede `route_id` einer Fahrt gibt es in `stg_routes`. |
| eigener Test (englisch singular test) | eine SQL-Datei im Ordner `tests/` | eine Abfrage, die die Zeilen liefert, die es nicht geben darf | Kein `n_trips` ist kleiner oder gleich null. Jeder der 14 Tage kommt im Mart vor. |

- Beide Arten sind am Ende eine Abfrage. Ein Test ist bestanden, wenn sie keine Zeile
  liefert.
- Ein gescheiterter Test ist ein Fehler: dbt baut nicht, was auf dem geprüften dbt-Modell
  aufbaut, und endet mit einem Exit-Code ungleich null. Der Job scheitert, und damit der
  Workflow in Lektion 2 oder der Task in Lektion 5.
- Ein Test kann auf Warnen gestellt sein (`severity: warn`). Dann meldet dbt `WARN` und baut
  weiter. In Lektion 3 warnt so der Test `assert_extracted_stations_exist`.

**Im Beispiel** kommt ein eigener Test dazu, `tests/assert_min_two_trips_per_route.sql`. Eine
Linie mit einer einzigen Fahrt ist verdächtig, aber nicht falsch. Darum warnt der Test nur:

```sql
{{ config(severity='warn') }}

select
    route_id,
    n_trips
from {{ ref('trips_per_route') }}
where n_trips < 2
```

Seit der sechsten Fahrt gibt es die Linie `r3` mit einer Fahrt. Die Abfrage liefert diese
Zeile, und dbt meldet sie, ohne zu scheitern:

```
5 of 5 WARN 1 assert_min_two_trips_per_route ................................... [WARN 1 in 0.01s]
Done. PASS=4 WARN=1 ERROR=0 SKIP=0 NO-OP=0 REUSED=0 TOTAL=5
```

Ohne die erste Zeile der Datei steht dort `FAIL 1` und `ERROR=1`, und dbt endet mit einem
Fehler.

## Das dbt-Projekt

Das dbt-Projekt ist der Ordner mit allem, was dbt braucht, im Kurs `transform/`.

| Datei oder Ordner | Inhalt | Im Kurs |
|---|---|---|
| `dbt_project.yml` | der Name des dbt-Projekts, Einstellungen für ganze Ordner, Variablen | die Variable `window_days`, die Länge des Fensters von 14 Tagen |
| `profiles.yml` | wohin dbt sich verbindet: Datenbank, Standort, Anmeldung | BigQuery in `europe-west6`. Das Google-Cloud-Projekt kommt aus der Umgebungsvariable `DBT_PROJECT`. |
| `models/` | die dbt-Modelle, dazu `sources.yml` und `schema.yml` | ein Unterordner pro Schicht |
| `tests/` | die eigenen Tests | je eine Datei pro Test, in Lektion 2 und 3 |
| `macros/` | Makros: Stücke der Vorlage, die mehrere dbt-Modelle benutzen | `latest_version()` wählt die neueste Version des Fahrplans. `generate_schema_name` sorgt dafür, dass die Datasets genau `staging`, `intermediate` und `marts` heissen. |
| `seeds/` | kleine CSV-Dateien, die dbt als Tabellen lädt | `vbl_bahnhoefe.csv` in Lektion 3 |

Das dbt-Projekt sagt, was gebaut wird. Das Profil sagt, wo. Darum läuft dasselbe dbt-Projekt
in Lektion 5 unverändert in einem zweiten Google-Cloud-Projekt: Nur `DBT_PROJECT` hat dort
einen anderen Wert.

**Im Beispiel** kommt ein Seed dazu, `seeds/linien.csv`, mit dem Namen jeder Linie:

```csv
route_id,route_name
r1,Linie 1
r2,Linie 2
r3,Linie 3
```

Der Mart liest den Seed mit `ref()`, wie ein dbt-Modell:

```sql
select
    route_id,
    route_name,
    count(*) as n_trips
from {{ ref('stg_trips') }}
left join {{ ref('linien') }} using (route_id)
group by route_id, route_name
```

Die Ausgabe von `dbt build` am Ende, gekürzt. Der Seed hat kein eigenes Schema und liegt
darum im Schema aus dem Profil:

```
1 of 6 OK created sql incremental model staging.stg_trips ...................... [OK in 0.12s]
2 of 6 OK loaded seed file main.linien ......................................... [INSERT 3 in 0.05s]
5 of 6 OK created sql table model marts.trips_per_route ........................ [OK in 0.08s]
6 of 6 WARN 1 assert_min_two_trips_per_route ................................... [WARN 1 in 0.01s]
Done. PASS=5 WARN=1 ERROR=0 SKIP=0 NO-OP=0 REUSED=0 TOTAL=6
```

Aus zwei SQL-Dateien ist ein dbt-Projekt mit den Ordnern geworden, die auch `transform/` im
Kurs hat:

```mermaid
flowchart LR
  R["raw.trips<br/>Rohtabelle, 6 Zeilen"]
  L["linien<br/>Seed, 3 Zeilen"]
  S["stg_trips<br/>inkrementell, 2 Tests"]
  M["trips_per_route<br/>3 Zeilen"]
  T["assert_min_two_trips_per_route<br/>eigener Test, warnt"]
  R --> S --> M --> T
  L --> M
```

```
exkurs/
├── dbt_project.yml
├── profiles.yml
├── macros/
│   └── generate_schema_name.sql
├── models/
│   ├── schema.yml
│   ├── staging/
│   │   └── stg_trips.sql
│   └── marts/
│       └── trips_per_route.sql
├── seeds/
│   └── linien.csv
└── tests/
    └── assert_min_two_trips_per_route.sql
```

## Befehle

| Befehl | Was er tut |
|---|---|
| `dbt build` | baut Seeds und dbt-Modelle und führt die Tests aus, alles in der Reihenfolge des Graphen. Mit diesem Befehl startet der Job `transform-gtfs`. |
| `dbt run` | baut nur die dbt-Modelle |
| `dbt test` | führt nur die Tests aus |
| `dbt compile` | übersetzt die Vorlagen in SQL, ohne etwas zu bauen. Das Ergebnis liegt unter `target/compiled/`. |
| `--select NAME` | beschränkt einen Befehl auf ein dbt-Modell. Mit `--select NAME+` kommt alles dazu, was darauf aufbaut. |
| `--full-refresh` | baut inkrementelle Tabellen ganz neu, ohne den Teil in `is_incremental()` |

## dbt im Kurs

| Wo | Was von dbt vorkommt |
|---|---|
| [Tutorial zur Datenanalyse](https://github.com/vp-82/daeng-hs26/blob/main/TUTORIAL.md) | dbt auf dem Laptop, mit DuckDB als Datenbank |
| [Lektion 2](LEKTION-2.md) | Das dbt-Projekt entsteht aus `transform/SPEC.md`: fünf Rohtabellen als Sources, sieben dbt-Modelle in drei Schichten, eingebaute und eigene Tests, zwei Makros. Es läuft als Job `transform-gtfs`. |
| [Lektion 3](LEKTION-3.md) | Das dbt-Projekt wächst: eine Seed-Tabelle und fünf dbt-Modelle. Eines davon ist inkrementell, weil es ein Sprachmodell aufruft, und ein Test warnt nur. |
| [Lektion 4](LEKTION-4.md) | dbt läuft unverändert als Teil der Pipeline. |
| [Lektion 5](LEKTION-5.md) | Das dbt-Projekt auf dem Stand von Lektion 2 läuft in einem zweiten Google-Cloud-Projekt. Die Tests sind dort die Qualitätsschranke der Pipeline. |

## Begriffe

| Begriff | Bedeutung |
|---|---|
| dbt-Modell | ein Baustein der Transformation: Abfrage, Konfiguration, Eigenschaften und Abhängigkeiten. Daraus baut dbt eine Tabelle oder eine View. |
| `ref()` | der Verweis auf ein anderes dbt-Modell. dbt setzt dafür den vollen Namen der Tabelle ein. |
| Source | eine Tabelle, die dbt nicht selbst baut, im Kurs die Tabellen in `raw`. Der Verweis darauf ist `source()`. |
| Graph | alle dbt-Modelle, Sources und Tests mit ihren Abhängigkeiten. dbt nennt ihn DAG, wie Airflow seine Pipelines. |
| Test | eine Behauptung über die Daten, als Abfrage nach Gegenbeispielen |
| Materialisierung | ob aus einem dbt-Modell eine Tabelle, eine View oder eine ergänzte Tabelle wird |
| Makro | ein Stück Vorlage mit einem Namen, das mehrere Dateien benutzen |
| Variable | ein Wert mit einem Namen, den dbt-Modelle und Tests gemeinsam benutzen, im Kurs `window_days` |
| Seed | eine kleine CSV-Datei im dbt-Projekt, die dbt als Tabelle lädt |
| Profil, Target | die Verbindung zur Datenbank. Ein Profil kann mehrere Targets haben, im Kurs gibt es eines, `prod`. |

## Gut zu wissen

- **dbt ist nur die Transformation.** Das Laden erledigt im Kurs der Job `ingest-gtfs`, den
  Zeitplan Workflows oder Airflow.
- **dbt läuft dort, wo man es startet.** Im Tutorial zur Datenanalyse war das dein Laptop,
  ab Lektion 2 ist es ein Cloud-Run-Job. Gerechnet wird immer in der Datenbank.
- **Zwei Hauptversionen.** dbt gibt es als v1 und als v2. Der Kurs benutzt v1, das Paket
  `dbt-core` in einer Version unter 2.

## Weiterlesen

| Seite | Was du dort findest |
|---|---|
| [What is dbt?](https://docs.getdbt.com/docs/introduction) | die Einführung des Herstellers |
| [dbt-Modelle](https://docs.getdbt.com/docs/build/models) | wie aus einer SQL-Datei eine Tabelle wird |
| [Materialisierungen](https://docs.getdbt.com/docs/build/materializations) | View, Tabelle, inkrementell und ephemeral im Vergleich |
| [Add data tests to your DAG](https://docs.getdbt.com/docs/build/data-tests) | eingebaute und eigene Tests |
| [How we structure our dbt projects](https://docs.getdbt.com/best-practices/how-we-structure/1-guide-overview) | Staging, Intermediate und Marts, mit den Gründen für jede Schicht |
| [dbt Learn](https://www.getdbt.com/dbt-learn) | kostenlose Online-Kurse des Herstellers, zum Einstieg "dbt Fundamentals" |
