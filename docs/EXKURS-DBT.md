# Exkurs: dbt

Fünf Minuten Hintergrund zu [Lektion 2](LEKTION-2.md): welches Problem dbt löst, wie es
arbeitet, und wie das an zwei Tabellen aussieht. Die Lektion lässt sich auch ohne diesen
Exkurs durcharbeiten.

## Wozu

Aus Rohdaten wird eine Antwort, indem man Tabellen aus Tabellen baut. Jede dieser Tabellen
ist das Ergebnis einer Abfrage. Ohne ein Programm dafür ist das ein Ordner mit SQL-Dateien,
und jemand muss wissen, wie man sie benutzt.

| Aufgabe | Ohne dbt | Mit dbt |
|---|---|---|
| eine Tabelle aus einer Abfrage bauen | `CREATE OR REPLACE TABLE ... AS SELECT ...`, von Hand geschrieben | Du schreibst nur das `SELECT`. Den Rest ergänzt dbt. |
| die Reihenfolge einhalten | Dateien nummerieren und sich daran halten | dbt liest die Reihenfolge aus den Verweisen zwischen den Dateien. |
| die Daten prüfen | eigene Abfragen, die jemand ausführen und ansehen muss | Tests in einer YAML-Datei. Sie laufen bei jedem `dbt build`. |
| ein Fehler in den Daten | landet im Ergebnis | hält alles auf, was auf der fehlerhaften Tabelle aufbaut |

dbt steht für data build tool. Es ist ein weit verbreitetes Programm für die Transformation
in einem Data Warehouse.

## Die Idee

- **Ein dbt-Modell ist eine Datei mit einem `SELECT`.** Der Name der Datei ist der Name der
  Tabelle. dbt macht daraus die Tabelle in der Datenbank.
- **Ein dbt-Modell verweist mit `ref()` auf ein anderes.** Aus diesen Verweisen kennt dbt
  die Abhängigkeiten und baut die Tabellen in der richtigen Reihenfolge.
- **Ein Test ist eine Behauptung über die Daten,** zum Beispiel "diese Spalte ist
  eindeutig". dbt macht daraus eine Abfrage, die nach Zeilen sucht, die der Behauptung
  widersprechen. Findet sie keine, ist der Test bestanden.
- **dbt rechnet nicht selbst.** Es schickt SQL an die Datenbank, im Kurs BigQuery. Dort
  entstehen die Tabellen, und dort laufen die Tests. dbt lädt auch keine Daten: Die
  Rohtabellen müssen schon da sein.

## Ein Beispiel

Eine verkleinerte Fassung dessen, was in Lektion 2 entsteht: zwei dbt-Modelle auf der
Rohtabelle `raw.trips`, die hier fünf Fahrten enthält.

```mermaid
flowchart LR
  R["raw.trips<br/>Rohtabelle, 5 Zeilen"]
  S["stg_trips<br/>Tests auf trip_id: unique, not_null"]
  M["trips_per_route<br/>2 Zeilen"]
  R --> S --> M
```

`models/stg_trips.sql` wählt die Spalten aus, die gebraucht werden:

```sql
select
    trip_id,
    route_id
from {{ source('raw', 'trips') }}
```

`models/trips_per_route.sql` zählt die Fahrten pro Linie. Die Zeile mit `ref()` sagt dbt,
dass diese Tabelle nach `stg_trips` gebaut wird:

```sql
select
    route_id,
    count(*) as n_trips
from {{ ref('stg_trips') }}
group by route_id
```

`models/schema.yml` nennt die Rohtabelle und zwei Tests:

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

`dbt build` baut die Tabellen und führt die Tests aus, in der Reihenfolge der
Abhängigkeiten. Die Ausgabe, gekürzt, aus einem Probelauf mit dbt 1.12 und DuckDB. In
BigQuery steht statt `main` das Dataset:

```
1 of 4 OK created sql table model main.stg_trips ............................... [OK in 0.13s]
2 of 4 PASS not_null_stg_trips_trip_id ......................................... [PASS in 0.05s]
3 of 4 PASS unique_stg_trips_trip_id ........................................... [PASS in 0.03s]
4 of 4 OK created sql table model main.trips_per_route ......................... [OK in 0.04s]
Done. PASS=4 WARN=0 ERROR=0 SKIP=0 NO-OP=0 REUSED=0 TOTAL=4
```

Steht dieselbe `trip_id` zweimal in den Rohdaten, scheitert der Test `unique`, und dbt baut
die Tabelle dahinter nicht:

```
3 of 4 FAIL 1 unique_stg_trips_trip_id ......................................... [FAIL 1 in 0.03s]
4 of 4 SKIP relation main.trips_per_route ...................................... [SKIP]
Done. PASS=2 WARN=0 ERROR=1 SKIP=1 NO-OP=0 REUSED=0 TOTAL=4
```

Die Tabelle `trips_per_route` behält ihren letzten guten Stand. Auf dieses Verhalten
verlässt sich die Pipeline im Kurs: Ein Fehler in den Rohdaten erreicht den Mart nicht.

## Begriffe

| Begriff | Bedeutung |
|---|---|
| dbt-Modell | eine Datei mit einem `SELECT`, aus der dbt eine Tabelle oder eine View baut |
| `ref()` | der Verweis auf ein anderes dbt-Modell. dbt setzt dafür den vollen Namen der Tabelle ein und kennt so die Reihenfolge. |
| Source | eine Tabelle, die dbt nicht selbst baut, hier `raw.trips`. Der Verweis darauf ist `source()`. |
| Test | eine Behauptung über die Daten. Eingebaut sind `unique`, `not_null`, `accepted_values` und `relationships`. |
| Materialisierung | ob aus einem dbt-Modell eine Tabelle oder eine View wird |
| `dbt build` | alle dbt-Modelle bauen und alle Tests ausführen, in der Reihenfolge der Abhängigkeiten |
| dbt-Projekt | der Ordner mit den dbt-Modellen, den Tests und der Konfiguration, im Kurs `transform/` |

## Gut zu wissen

- **dbt ist nur die Transformation.** Das Laden erledigt im Kurs der Job `ingest-gtfs`, den
  Zeitplan Workflows oder Airflow.
- **dbt läuft dort, wo man es startet.** Im Tutorial zur Datenanalyse war das dein Laptop
  mit DuckDB, ab Lektion 2 ist es ein Cloud-Run-Job mit BigQuery. Die dbt-Modelle sind in
  beiden Fällen SQL-Dateien.
- **Zwei Hauptversionen.** dbt gibt es als v1 und als v2. Der Kurs benutzt v1, das Paket
  `dbt-core` in einer Version unter 2.

## Weiterlesen

| Seite | Was du dort findest |
|---|---|
| [What is dbt?](https://docs.getdbt.com/docs/introduction) | die Einführung des Herstellers |
| [dbt-Modelle](https://docs.getdbt.com/docs/build/models) | wie aus einer SQL-Datei eine Tabelle wird |
| [Add data tests to your DAG](https://docs.getdbt.com/docs/build/data-tests) | die Tests, mit den vier eingebauten |
| [How we structure our dbt projects](https://docs.getdbt.com/best-practices/how-we-structure/1-guide-overview) | Staging, Intermediate und Marts, der Aufbau aus Lektion 2 |
| [dbt Learn](https://www.getdbt.com/dbt-learn) | kostenlose Online-Kurse des Herstellers, zum Einstieg "dbt Fundamentals" |
| [Tutorial zur Datenanalyse](https://github.com/vp-82/daeng-hs26/blob/main/TUTORIAL.md) | dbt auf dem Laptop mit DuckDB, aus diesem Kurs |
