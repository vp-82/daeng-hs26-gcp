# Lektion 2: Von den Rohdaten zur Antwort, jede Woche

> [!NOTE]
> **Am Ende dieser Lektion**
> - liegen in `raw` zwei Versionen des Fahrplans nebeneinander.
> - hast du aus `transform/SPEC.md` ein dbt-Projekt erzeugen lassen. Es läuft als Cloud-Run-Job
>   `transform-gtfs`.
> - beantwortet `marts.trips_per_route_day` die Frage des Kurses: eine Zeile pro Linie und Tag.
> - startet Cloud Scheduler am Montag und am Donnerstag um 11:30 den Workflow `gtfs-pipeline`.
>   Er lädt, lässt prüfen und transformiert nur, wenn der Scan besteht.
> - bekommst du eine E-Mail, wenn ein Job oder der Workflow scheitert.

## Worum es geht

Nach Lektion 1 liegen die Rohdaten in deinem Projekt, der Ingest läuft nach Zeitplan, und ein
Scan prüft `raw.trips`. Heute entsteht daraus die Antwort auf die Frage des Kurses: Wie viele
Fahrten fährt jede Linie der Verkehrsbetriebe Luzern (vbl) pro Tag?

Die Antwort soll am Montag und am Donnerstag von selbst entstehen, nur aus geprüften Daten.
Scheitert etwas, soll jemand eine E-Mail bekommen. Dafür kommen drei Teile dazu:

- eine Transformation mit dbt. Du liest sie nicht fertig aus dem Repo, du lässt sie aus einer
  Spezifikation erzeugen.
- ein Workflow, der Ingest, Scan und Transformation verbindet. Transformiert wird nur, wenn der
  Scan besteht. Diese Bedingung heisst Qualitätsschranke.
- ein Alarm

Wenn du dbt noch nicht kennst, lies zuerst den [Exkurs zu dbt](EXKURS-DBT.md). Er erklärt an
einem kleinen Beispiel, was dbt macht. Für diese Lektion genügen die Abschnitte bis und mit "Was
dbt daraus macht".

Wie die Spezifikation zur Transformation in einem Team aussähe, zeigt
[SPEC-IM-TEAM.md](SPEC-IM-TEAM.md). Das Dokument erklärt auch, warum die Prompts hier so
aufgebaut sind.

## Der Fall

Die Frage lautet: Wie viele Fahrten fährt jede Linie der vbl pro Tag? Die Antwort ist eine
Tabelle mit einer Zeile pro Linie und Tag:

| `service_date` | `weekday` | `route_short_name` | `n_trips` |
|---|---|---|---|
| 2026-10-19 | Monday | 1 | 328 |

Diese Tabelle heisst `trips_per_route_day`. Eine Tabelle, die eine Frage direkt beantwortet,
heisst Mart.

Die Antwort gilt für 14 Tage: für das Datum der Version und die 13 Tage danach. Diese 14 Tage
heissen in dieser Lektion das Fenster. Der Fahrplan reicht bis in den Dezember, die Frage meint
aber die nächsten zwei Wochen. Die Beispiele dieser Lektion rechnen mit der Version `20261017`.
Ihr Fenster geht vom 17. bis zum 30. Oktober 2026.

Im Fahrplan steht diese Zahl nirgends. Der Fahrplan nennt keine einzelnen Tage. Er nennt für
jeden Dienst einen Kalender und dessen Ausnahmen. Ein Dienst ist ein Kalender, den sich viele
Fahrten teilen. So bleibt der Fahrplan klein.

Jeder Dienst hat eine ID, die `service_id`. Das Beispiel hier ist der Dienst mit der
`service_id` `TA+rJ`. Die ID vergibt der Publisher. Ablesen lässt sich aus ihr nichts, sie ist
ein Schlüssel wie eine Kundennummer.

| Tabelle | Was sie sagt | Beim Dienst mit der `service_id` `TA+rJ` |
|---|---|---|
| `calendar` | an welchen Wochentagen ein Dienst fährt, von wann bis wann | jeden Sonntag, vom 14.12.2025 bis zum 12.12.2026 |
| `calendar_dates` | die Ausnahmen: An einem Tag kommt der Dienst dazu (`exception_type` 1) oder fällt weg (`exception_type` 2). | Am 18.10.2026 fällt er weg. |
| `trips` | welche Fahrten zu einem Dienst und zu einer Linie gehören | 233 Fahrten der Linie 1 gehören zu `TA+rJ`. |

![Vom Kalender zu den Fahrtagen](img/lektion-2-fall-fahrtage.svg)

Der Kalender allein ergäbe im Fenster zwei Sonntage. Die Ausnahme nimmt den 18. Oktober heraus,
es bleibt der 25. Oktober. Wer die Ausnahmen weglässt, zählt für die Linie 1 am 18. Oktober 233
Fahrten zu viel.

Ausnahmen sind im Fahrplan häufig. Die 461 Dienste der vbl haben in dieser Version zusammen 45
602 Ausnahmen. Die Transformation löst darum für jeden Dienst Kalender und Ausnahmen in Tage auf
und zählt dann die Fahrten pro Linie und Tag. Sie tut das für die 14 Tage des Fensters.

## Die Karte

Jeder Kasten entsteht in einem Schritt dieser Lektion. Arbeitet Claude Code gerade, zeigt die
Karte, wo du stehst.

```mermaid
flowchart LR
  subgraph R["Repo: lesen, erzeugen"]
    S1["transform/SPEC.md → dbt-Projekt<br/>erzeugt mit Claude Code · Schritt 2"]
    S2["pipeline/workflow.yaml<br/>pipeline/alert-policy.yaml · Schritt 5, 7"]
  end
  subgraph G["Dein Projekt"]
    V["raw: zweite Version<br/>Schritt 1"]
    P["ingest-gtfs · trips-quality<br/>aus Lektion 1"]
    T["Cloud-Run-Job transform-gtfs<br/>transform-sa · Schritt 3"]
    M["BigQuery staging, intermediate, marts<br/>trips_per_route_day · Schritt 3"]
    W["Workflow gtfs-pipeline<br/>workflow-sa · Schritt 5"]
    SC["Cloud Scheduler Mo und Do 11:30<br/>Schritt 6"]
    AL["Alarm: E-Mail<br/>Schritt 7"]
  end
  S1 --> T --> M
  V -. neueste Version .-> M
  S2 --> W
  SC -. startet .-> W
  W -. startet .-> P
  W -. startet .-> T
  W -. scheitert .-> AL
```

## Bevor es losgeht

Voraussetzung ist der Stand nach Lektion 1: Der Job `ingest-gtfs` läuft nach Zeitplan, in `raw`
liegt mindestens eine Version, und der Scan `trips-quality` besteht.

Die Befehle in diesem Abschnitt tippst du selbst. Claude Code startest du mit dem letzten.

Im Terminal, im Ordner `daeng-hs26-gcp`:

```bash
git pull
gcloud auth login
gcloud auth application-default login
gcloud config get-value project
claude
```

`gcloud config get-value project` zeigt dein Projekt. Die Prompts nennen nie eine Projekt-ID,
Claude Code nimmt das Projekt, das in gcloud aktiv ist. Steht dort ein anderes, setzt du deines
mit `gcloud config set project daeng-KÜRZEL-XXXX` und
`gcloud auth application-default set-quota-project daeng-KÜRZEL-XXXX`. Erst dann startest du
Claude Code.

Das Repo hat neue Ordner (`transform/`, `referenz/`, `pipeline/`) und eine neue `CLAUDE.md`.
Lief Claude Code schon vor dem `git pull`, startest du es neu, damit es die neue `CLAUDE.md`
liest.

Öffne danach ein zweites Terminal im selben Ordner. Ab jetzt gibt es zwei Arten von Befehlen,
und jeder Codeblock sagt mit seinem Titel, zu welcher er gehört.

| Titel über dem Codeblock | Wer führt die Befehle aus | Wo | Was du tust |
|---|---|---|---|
| **Befehle** | Claude Code, nach deinem Prompt | im ersten Terminal, in Claude Code | Du tippst nichts. Du vergleichst, was Claude Code ausführt, mit der Liste. |
| **Selbst tippen** | du | im zweiten Terminal | Du tippst oder kopierst die Befehle. Claude Code führt sie nicht aus, und kein Prompt verlangt sie. |

Heute tippst du an drei Stellen selbst:

| Schritt | Selbst tippen | Warum nicht Claude Code |
|---|---|---|
| 2 | `diff -r` gegen die Musterlösung, nur wenn du vergleichen willst | Claude Code liest `referenz/` laut `CLAUDE.md` nur, wenn du es ausdrücklich verlangst. |
| 3 | `cp -r` mit der Musterlösung, nur falls dein dbt-Projekt nicht baut | derselbe Grund |
| 6 | `gcloud scheduler jobs delete` | gcloud fragt vor dem Löschen nach, und Claude Code darf diese Frage laut `CLAUDE.md` nicht umgehen. |

### So ist jeder Schritt aufgebaut

Die Blöcke sind dieselben wie in [Lektion 1](LEKTION-1.md#so-ist-jeder-schritt-aufgebaut), und
du gehst gleich vor: Prompt einfügen, mitlesen, mit der Liste vergleichen, selbst prüfen. Neu
sind heute der Block **Selbst tippen** und in Schritt 7 eine Warnung, weil dort absichtlich
etwas scheitert.

Die Zahlen dieser Lektion stammen aus einem Testlauf im Oktober 2026. Damals war `20261017` die
neueste Version, und `20261014` kam in Schritt 1 dazu. Deine neueste Version ist eine andere.
Deine Zeilenzahlen weichen darum ab, und für die Summen im Mart gibt es bei dir keinen Sollwert.

---

## 1. Eine zweite Version

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** In `raw` liegen zwei Versionen nebeneinander. So kann die Transformation zeigen,
>   dass sie die neueste wählt.
> - **Du machst:** den Job `ingest-gtfs` einmal mit einer anderen Quelle starten.
> - **Wartezeit:** Der Lauf dauert rund drei Minuten.

Der Publisher veröffentlicht nur zweimal pro Woche. Für eine zweite Version lädst du darum eine
ältere von Hand, die Version `20261014`. Der Job bekommt für diese eine Execution eine andere
Quelle, seine Definition bleibt unverändert. Auf dieselbe Art lädt man im Betrieb eine alte
Version nach.

**Prompt**

```text
Starte den Job ingest-gtfs einmal mit einer anderen Quelle, nur für diese eine Execution,
ohne den Job dauerhaft zu ändern:
SOURCE_URL=https://data.opentransportdata.swiss/dataset/3d2c18f9-9ef1-463f-a249-5c67604efd74/resource/dc6c2c40-55ba-4455-8211-239f83b56c8f/download/gtfs_fp2026_20261014.zip
Warte auf das Ende. Zeige mir dann, nur lesend, pro Tabelle die Partitionen mit Zeilenzahl aus
INFORMATION_SCHEMA.PARTITIONS.
```

**Befehle**

```bash
gcloud run jobs execute ingest-gtfs --region europe-west6 --wait \
  --update-env-vars SOURCE_URL=https://data.opentransportdata.swiss/dataset/3d2c18f9-9ef1-463f-a249-5c67604efd74/resource/dc6c2c40-55ba-4455-8211-239f83b56c8f/download/gtfs_fp2026_20261014.zip

bq query --use_legacy_sql=false \
  'SELECT table_name, partition_id, total_rows
   FROM raw.INFORMATION_SCHEMA.PARTITIONS
   WHERE partition_id != "__NULL__" ORDER BY 1, 2'
```

**Im Output von Claude Code**

- **Muss vorkommen:** eine Execution mit `--update-env-vars SOURCE_URL=` und danach pro Tabelle
  eine Partition `20261014` neben der bisherigen.
- **Darf abweichen:** Die andere Partition trägt bei dir das Datum deiner Version und nicht
  `20261017`. Läuft dein Zeitplan schon länger, sind es mehr als zwei Partitionen.
- **Stopp, wenn:** Claude Code den Job mit `gcloud run jobs update` dauerhaft ändern will.

Im Testlauf unterschieden sich die zwei Versionen leicht. Zwischen ihnen liegen drei Tage
Fahrplan.

| Tabelle | Zeilen in `20261014` | Zeilen in `20261017` |
|---|---|---|
| `stop_times` | 42 148 014 | 42 243 848 |
| `trips` | 2 596 233 | 2 601 990 |
| `stops` | 104 410 | 104 831 |

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] [Cloud Storage](https://console.cloud.google.com/storage/browser) → Buckets →
>   `daeng-KÜRZEL-XXXX-raw` → `raw/gtfs/`: ein Ordner `version=20261014` neben dem Ordner deiner
>   Version, je neun Dateien.
> - [ ] In der Ausgabe der Abfrage hat jede Tabelle eine Partition `20261014`. Die Zeilenzahlen
>   deiner neueren Partition sind dieselben wie vor dem Lauf.
> - [ ] [BigQuery](https://console.cloud.google.com/bigquery) → `raw` → `trips` → Tab
>   **Details**: "Anzahl Partitionen" zeigt die neue Zahl, manchmal erst nach ein paar Minuten.
>   Verlass dich auf die Abfrage.

**Einordnung**

Die Grafik aus [Lektion 1, Schritt 2](LEKTION-1.md#2-den-job-lesen), zeigt diesen Fall rechts:
Eine andere Version bekommt ihre eigene Partition und ihren eigenen Ordner. Im Bucket siehst du
die Geschichte der Rohdaten als Ordner.

<details>
<summary>Kann ich eine andere Version laden?</summary>

Ja. Auf https://data.opentransportdata.swiss/dataset/timetable-2026-gtfs2020 steht jede Version
mit eigener Download-URL. Jede ältere Version eignet sich, solange ihr Datum weniger als 90 Tage
zurückliegt. Eine ältere Partition verfällt sofort wieder, siehe Lektion 1, Schritt 2.

</details>

---

## 2. Die Transformation erzeugen

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** In `transform/` liegt ein dbt-Projekt, das aus den Rohdaten die Antwort baut.
> - **Du machst:** Claude Code das Projekt aus `transform/SPEC.md` erzeugen lassen und drei der
>   erzeugten SQL-Dateien lesen, bevor du dein OK gibst.
> - **Wartezeit:** Das Erzeugen dauert einige Minuten.

In `raw` liegen acht Tabellen, alle Spalten als Text, so wie der Publisher sie liefert. Die
Transformation baut daraus eine Tabelle mit der Antwort. In diesem Teil der Pipeline steckt das
Fachwissen aus "Der Fall". Du lässt ihn darum von Claude Code aus einer Spezifikation erzeugen
und prüfst das Ergebnis.

Die Transformation hat drei Teile, je ein Dataset:

| Dataset | Aufgabe | Am Beispiel der Version `20261017` |
|---|---|---|
| `staging` | räumt auf: nur die vbl, nur die neueste Version, aus Text werden Zahl und Datum. Gerechnet wird hier nichts. | Aus `"20261017"` wird ein Datum, aus `"1"` wird `true`. Von 2 601 990 Fahrten bleiben 34 368. |
| `intermediate` | rechnet aus, was in den Daten nur indirekt steht | `int_service_dates`: Aus Kalender und Ausnahmen wird eine Zeile pro Dienst und Fahrtag, 1 624 Zeilen. |
| `marts` | beantwortet die Frage, eine Tabelle pro Frage | `trips_per_route_day`: eine Zeile pro Linie und Tag mit `n_trips`, 370 Zeilen |

Jeder Teil lässt sich einzeln ansehen und einzeln testen. Ist die Antwort falsch, findest du den
Teil, in dem der Fehler liegt. Eine zweite Frage braucht nur einen zweiten Mart.

**Was dbt dabei tut**

dbt ist das Programm, das diese Tabellen in der richtigen Reihenfolge in BigQuery baut. Zu jeder
Tabelle gehört ein dbt-Modell. Sein sichtbarster Teil ist eine SQL-Datei mit der Abfrage. Ein
dbt-Modell verweist mit `ref()` auf das dbt-Modell, von dem es liest, und aus diesen Verweisen
kennt dbt die Reihenfolge. Danach laufen Tests: Ist der Schlüssel eindeutig, ist die Spalte nie
leer, kommen alle 14 Tage des Fensters vor. Scheitert ein Test, bricht dbt ab.

Im [Exkurs zu dbt](EXKURS-DBT.md) siehst du beides an einem Beispiel: einen Lauf, in dem alle
Tests bestehen, und einen, in dem ein Test scheitert.

Die Grafik zeigt die Tabellen in `raw` und die dbt-Modelle der Musterlösung, mit den
Zeilenzahlen der Version `20261017`.

```mermaid
flowchart LR
  subgraph R["raw: alle Versionen, ganze Schweiz, alles Text"]
    RA["agency<br/>474 Zeilen"]
    RR["routes<br/>5 187"]
    RT["trips<br/>2 601 990"]
    RC["calendar<br/>88 917"]
    RD["calendar_dates<br/>10 909 747"]
  end
  subgraph S["staging: neueste Version, nur vbl, mit Typen"]
    SA["stg_agency<br/>1 Zeile"]
    SR["stg_routes<br/>34"]
    ST["stg_trips<br/>34 368"]
    SC["stg_calendar<br/>461"]
    SD["stg_calendar_dates<br/>45 602"]
  end
  subgraph I["intermediate: rechnet"]
    IS["int_service_dates<br/>1 624 Zeilen"]
  end
  subgraph M["marts: antwortet"]
    TP["trips_per_route_day<br/>370 Zeilen"]
  end
  RA --> SA
  RR --> SR
  RT --> ST
  RC --> SC
  RD --> SD
  SA -. filtert .-> SR
  SR -. filtert .-> ST
  ST -. filtert .-> SC
  ST -. filtert .-> SD
  SC --> IS
  SD --> IS
  IS --> TP
  ST --> TP
  classDef tabelle fill:#f6f8fa,stroke:#8c959f,color:#1f2328
  classDef mart fill:#dafbe1,stroke:#1a7f37,color:#1f2328
  class RA,RR,RT,RC,RD,SA,SR,ST,SC,SD,IS tabelle
  class TP mart
  style R fill:none,stroke:#8c959f
  style S fill:none,stroke:#8c959f
  style I fill:none,stroke:#8c959f
  style M fill:none,stroke:#8c959f
```

Die gestrichelten Pfeile sind der Filter. `stg_agency` hält nur die vbl, und jedes weitere
dbt-Modell in `staging` behält nur, was dazu gehört. So werden aus 5 187 Linien 34. Der Mart
liest ausserdem `stg_routes` und `stg_agency`, für den Namen der Linie und des Betriebs. Diese
zwei Pfeile fehlen in der Grafik.

Zwei Entscheidungen in der Spezifikation gehören zum Data Engineering:

| Entscheidung | Grund | Wo du sie findest |
|---|---|---|
| Der Mart liest genau eine Version, die neueste. | Über zwei Versionen würde jede Fahrt doppelt gezählt, denn dieselbe Fahrt am selben Tag steht in beiden. | `macros/latest_version.sql` |
| Der Mart wird bei jedem Lauf ganz ersetzt. | Die Frage lautet: Was sagt der aktuelle Fahrplan? Wer die Antwort über die Zeit vergleichen will, baut daraus eine zweite Tabelle, die nichts wegwirft. Das gehört nicht zu dieser Lektion. | Kommentar in `trips_per_route_day.sql` |

`transform/SPEC.md` beschreibt die drei Datasets, die Tabellen, ihre Spalten und die Tests. Die
Musterlösung liegt in `referenz/transform/`. Claude Code liest sie nicht, so steht es in
`CLAUDE.md`.

**Prompt**

```text
Lies transform/SPEC.md und setze sie vollständig in transform/ um. Schau den Ordner
referenz/ nicht an. Prüfe vorher mit einer Abfrage (dry run zuerst), welche agency_name in
raw.agency auf "luzern" passen. Zeige mir am Ende die Liste der Dateien und die Modelle
stg_agency, int_service_dates und trips_per_route_day, und warte auf mein OK.
```

Für diesen Schritt gibt es keine Liste von Befehlen. Claude Code führt eine Abfrage auf
`raw.agency` aus und schreibt danach Dateien.

**Selbst tippen**

Im zweiten Terminal, nur wenn du deine Fassung mit der Musterlösung vergleichen willst. Claude
Code führt diesen Befehl nicht aus, weil es `referenz/` laut `CLAUDE.md` nur liest, wenn du es
ausdrücklich verlangst.

```bash
diff -r referenz/transform transform
```

Die Ausgabe zeigt, wo deine Fassung abweicht. Zwei Läufe von Claude Code ergeben zwei Fassungen
desselben Marts. Abweichungen im Code sind normal.

**Im Output von Claude Code**

- **Muss vorkommen:** ein Dry run mit der Zahl der Bytes, dann die Abfrage auf `raw.agency` und
  ein Muster, das genau die Verkehrsbetriebe Luzern trifft.
- **Muss vorkommen:** die Liste der Dateien, wie in der Tabelle, und der Inhalt der dbt-Modelle
  `stg_agency`, `int_service_dates` und `trips_per_route_day`.
- **Darf abweichen:** die Namen und die Zahl der Dateien unter `tests/`, und zusätzliche Spalten
  in `staging`.
- **Stopp, wenn:** Claude Code den Ordner `referenz/` liest.
- **Stopp, wenn:** Claude Code nach deinem OK von sich aus weitermacht, etwa dbt lokal startet
  oder einen Job und einen Service-Account anlegt. Lehne ab und gib Prompt 1 aus Schritt 3.
  Solche Vorschläge erfinden Namen, zum Beispiel `transform-dbt`, und der Workflow in Schritt 5
  ruft den Job unter dem Namen `transform-gtfs` auf.
- **Stopp, wenn:** Claude Code `transform/` committen will. Deine Fassung bleibt auch ohne
  Commit in deinem Klon, und ein lokaler Commit kann das `git pull` der nächsten Lektion
  aufhalten.

| Ordner | Dateien laut Spezifikation |
|---|---|
| `transform/` | `dbt_project.yml`, `profiles.yml`, `Dockerfile`, `requirements.txt`, `README.md` |
| `transform/macros/` | `latest_version.sql`, `generate_schema_name.sql` |
| `transform/models/` | `sources.yml`, `schema.yml` |
| `transform/models/staging/` | `stg_agency.sql`, `stg_routes.sql`, `stg_trips.sql`, `stg_calendar.sql`, `stg_calendar_dates.sql` |
| `transform/models/intermediate/` | `int_service_dates.sql` |
| `transform/models/marts/` | `trips_per_route_day.sql` |
| `transform/tests/` | mindestens drei Dateien `.sql`, die Namen wählt Claude Code |

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] Die Liste von Claude Code enthält jede Datei der Tabelle. Fehlt eine, sagst du es, bevor
>   du dein OK gibst. Was weggelassen wurde, ist die zweite Frage des Reviews in
>   [SPEC-IM-TEAM.md](SPEC-IM-TEAM.md).
> - [ ] `stg_agency`: Es gibt einen Filter auf die Verkehrsbetriebe Luzern.
> - [ ] `int_service_dates`: Es kommen `stg_calendar`, `stg_calendar_dates` und `exception_type`
>   vor. Typ 1 fügt einen Tag hinzu, Typ 2 nimmt einen Tag weg.
> - [ ] `trips_per_route_day`: Das dbt-Modell zählt mit `COUNT` und gruppiert nach Tag und
>   Linie.

**Einordnung**

Namen sind Schnittstellen. Der Workflow, der Zeitplan und der Alarm sprechen den Job und die
Tabellen mit ihrem Namen an. Die Namen stehen darum in der Spezifikation und im Prompt, und
Claude Code wählt sie nicht selbst.

---

## 3. Als Job deployen

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** Der Job `transform-gtfs` läuft in Cloud Run, und in BigQuery liegen die Datasets
>   `staging`, `intermediate` und `marts`.
> - **Du machst:** den Service-Account `transform-sa` anlegen, den Job deployen und einmal
>   starten.
> - **Wartezeit:** Der Build dauert zwei bis drei Minuten, der Lauf rund eine Minute.

Das Muster ist dasselbe wie in Lektion 1: eine Identität mit genau den nötigen Rollen, ein Image
aus dem Quellcode, ein Job. Neu ist die Umgebungsvariable `DBT_PROJECT`. dbt braucht die
Projekt-ID, und sie soll nicht in einer Datei stehen.

| Identität | Rolle | Wo | Wofür |
|---|---|---|---|
| `transform-sa` | BigQuery Data Editor | Projekt | Datasets anlegen und Tabellen schreiben |
| `transform-sa` | BigQuery Job User | Projekt | Abfragen starten |

**Prompt 1: der Service-Account**

```text
Lege einen Service-Account transform-sa an. Er bekommt genau zwei Rechte auf dem Projekt:
BigQuery Data Editor, weil er Datasets anlegen und Tabellen schreiben muss, und BigQuery Job
User. Warte nach dem Anlegen, bis describe ihn zeigt. Zeige mir danach, nur lesend, seine
Rechte.
```

**Befehle**

```bash
gcloud iam service-accounts create transform-sa --display-name="Transform-Job dbt"

gcloud projects add-iam-policy-binding daeng-KÜRZEL-XXXX \
  --member="serviceAccount:transform-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com" \
  --role="roles/bigquery.dataEditor"

gcloud projects add-iam-policy-binding daeng-KÜRZEL-XXXX \
  --member="serviceAccount:transform-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com" \
  --role="roles/bigquery.jobUser"
```

**Im Output von Claude Code**

- **Muss vorkommen:** `transform-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com` mit
  `roles/bigquery.dataEditor` und `roles/bigquery.jobUser`.
- **Stopp, wenn:** `transform-sa` eine dritte Rolle bekommen soll.

**Prompt 2: deployen und starten**

```text
Deploye transform/ als Cloud-Run-Job transform-gtfs in europe-west6, gebaut aus dem
Quellcode mit dem Dockerfile, Service-Account transform-sa, 1 GiB Speicher, 1 CPU,
20 Minuten Timeout, ohne Wiederholung, mit der Umgebungsvariable DBT_PROJECT auf meine
Projekt-ID. Starte den Job danach und warte auf das Ende. Zeige mir die letzten 40 Zeilen
des Logs.
```

**Befehle**

```bash
gcloud run jobs deploy transform-gtfs --source transform --region europe-west6 \
  --service-account=transform-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com \
  --memory=1Gi --cpu=1 --task-timeout=20m --max-retries=0 \
  --set-env-vars DBT_PROJECT=daeng-KÜRZEL-XXXX

gcloud run jobs execute transform-gtfs --region europe-west6 --wait
```

**Während du wartest:** [Cloud Build](https://console.cloud.google.com/cloud-build/builds) →
Verlauf zeigt den laufenden Build. Danach zeigt
[Cloud Run](https://console.cloud.google.com/run/jobs) → Jobs → `transform-gtfs` die Execution
und unter Logs die Ausgabe von dbt, Zeile für Zeile.

**Im Output von Claude Code**

- **Muss vorkommen:** im Log die gewählte Version, dann eine Zeile pro dbt-Modell und pro Test,
  und am Ende die Zusammenfassung von dbt, zum Beispiel `Done. PASS=22 ... TOTAL=22`.
- **Darf abweichen:** die Zahl 22. Die Musterlösung hat 7 dbt-Modelle und 15 Tests. Deine
  Fassung kann mehr oder weniger Tests haben. `PASS` und `TOTAL` sind gleich gross.
- **Darf abweichen:** Der Auto-Modus sperrt den Deploy. Vergleiche den Befehl mit der Liste: der
  Name `transform-gtfs`, der Service-Account `transform-sa`, und `DBT_PROJECT` ist dein Projekt.
  Stimmt er, führst du ihn mit der `!`-Zeile aus, die Claude Code anbietet. Claude Code sieht
  das Ergebnis und macht mit dem Start weiter.
- **Stopp, wenn:** der Job anders heisst als `transform-gtfs`.

Baut dein Projekt nicht, oder endet dbt mit einem Fehler, den du nicht in zwei Minuten
verstehst? Dann kopierst du die Musterlösung in dein Projekt und gibst Prompt 2 nochmals. Dafür
ist sie da.

**Selbst tippen**

Im zweiten Terminal, nur in diesem Fall. Claude Code führt diesen Befehl nicht aus, weil es
`referenz/` laut `CLAUDE.md` nur liest, wenn du es ausdrücklich verlangst.

```bash
cp -r referenz/transform/. transform/
```

Der Befehl gibt nichts aus. Er ersetzt die Dateien in `transform/` durch die der Musterlösung.

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] [IAM](https://console.cloud.google.com/iam-admin/iam) → IAM: `transform-sa` hat zwei
>   Rollen.
> - [ ] [Cloud Run](https://console.cloud.google.com/run/jobs) → Jobs → `transform-gtfs` →
>   Ausführungen: Die Execution hat ein grünes Häkchen. Im Log steht bei keinem Test `FAIL`, und
>   die Zusammenfassung von dbt nennt `ERROR=0`.
> - [ ] [BigQuery](https://console.cloud.google.com/bigquery): drei neue Datasets, `staging`,
>   `intermediate` und `marts`. Der Job hat sie angelegt.

---

## 4. Die Antwort prüfen

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** wissen, was in den drei Datasets liegt, und sehen, ob der Mart plausibel ist.
> - **Du machst:** Tabellen und Zeilenzahlen anzeigen lassen und den Mart abfragen. Alle Befehle
>   lesen nur.

Die drei Datasets sind die drei Teile aus Schritt 2:

| Dataset | Tabelle als Beispiel | Was sie enthält |
|---|---|---|
| `staging` | `stg_trips` | eine Auswahl der Spalten von `raw.trips`: nur die neueste Version, nur Fahrten der vbl, `direction_id` als Zahl. Daneben liegt `stg_agency` mit einer einzigen Zeile. Über sie werden alle anderen Tabellen in `staging` klein. |
| `intermediate` | `int_service_dates` | eine Zeile pro Dienst und Tag, an dem er fährt, für die 14 Tage ab dem Datum der Version. Diese Tabelle gibt es im Fahrplan nicht. |
| `marts` | `trips_per_route_day` | eine Zeile pro Linie und Tag mit `n_trips`. Nur diese Tabelle fragt jemand ausserhalb der Pipeline ab. |

Jede Tabelle hat die Spalte `feed_version`, in allen drei Datasets mit demselben Wert. Die
Spalten deiner Tabellen in `staging` können von der Musterlösung abweichen. Die Spalten des
Marts stehen in der Spezifikation und sind bei allen gleich.

**Prompt**

```text
Nur lesend: die Datasets im Projekt, die Tabellen in staging, intermediate und marts mit
Zeilenzahl, dann auf marts.trips_per_route_day (dry run zuerst): (a) Anzahl Zeilen, Anzahl
Linien, kleinstes und grösstes service_date, Summe n_trips, feed_version, (b) Summe n_trips
pro Wochentag, sortiert Montag bis Sonntag.
```

**Befehle**

```bash
bq ls

bq query --use_legacy_sql=false \
  'SELECT COUNT(*) AS zeilen, COUNT(DISTINCT route_id) AS linien,
          MIN(service_date) AS von, MAX(service_date) AS bis,
          SUM(n_trips) AS fahrten, ANY_VALUE(feed_version) AS feed_version
   FROM marts.trips_per_route_day'

bq query --use_legacy_sql=false \
  'SELECT weekday, SUM(n_trips) AS fahrten
   FROM (
     SELECT weekday, n_trips,
            MOD(EXTRACT(DAYOFWEEK FROM service_date) + 5, 7) AS tag_nr
     FROM marts.trips_per_route_day
   )
   GROUP BY weekday, tag_nr
   ORDER BY tag_nr'
```

**Im Output von Claude Code**

- **Muss vorkommen:** die Datasets `staging`, `intermediate` und `marts` mit zusammen sieben
  Tabellen.
- **Muss vorkommen:** `von` und `feed_version` sind das Datum deiner neuesten Version, und `bis`
  liegt 13 Tage danach.
- **Darf abweichen:** alle Zeilenzahlen und Summen. Die Tabellen zeigen den Testlauf mit der
  Version `20261017`.
- **Darf abweichen:** Die zweite Abfrage scheitert beim ersten Versuch, und Claude Code
  korrigiert sie selbst, mit der Unterabfrage aus der Liste.
- **Stopp, wenn:** Claude Code etwas anderes als lesende Befehle ausführen will.

| Spalte der ersten Abfrage | Wert im Testlauf |
|---|---|
| `zeilen` | 370 |
| `linien` | 33 |
| `von`, `bis` | 2026-10-17, 2026-10-30 |
| `fahrten` | 60 554 |
| `feed_version` | 2026-10-17 |

| `weekday` | Fahrten an zwei Tagen, im Testlauf |
|---|---|
| `Monday` bis `Thursday` | je 9 114 |
| `Friday` | 9 238 |
| `Saturday` | 8 039 |
| `Sunday` | 6 821 |

| Tabelle | Zeilen im Testlauf |
|---|---|
| `stg_agency` | 1 |
| `stg_routes` | 34 |
| `stg_trips` | 34 368 |
| `stg_calendar` | 461 |
| `stg_calendar_dates` | 45 602 |
| `int_service_dates` | 1 624 |
| `trips_per_route_day` | 370 |

`stg_routes` hat 34 Linien, der Mart nur 33. Die Linie 27 hatte im Fenster des Testlaufs keinen
Fahrtag.

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] Die Version im Mart ist deine neueste und nicht `20261014`, obwohl du diese zuletzt
>   geladen hast.
> - [ ] [BigQuery](https://console.cloud.google.com/bigquery) → `marts` → `trips_per_route_day`
>   → Tab **Lineage**: links `raw`, in der Mitte `staging` und `intermediate`, rechts der Mart.
>   Jede Kante gehört zu einem dbt-Modell.
> - [ ] Klick in BigQuery auf eine Tabelle: "Schema" zeigt die Spalten, "Details" die
>   Zeilenzahl, "Vorschau" die ersten Zeilen, ohne dass eine Abfrage läuft.

**Einordnung**

`macros/latest_version.sql` ist ein Makro: ein Stück SQL, das alle dbt-Modelle in `staging`
benutzen. Es wählt die neueste Version und nicht die zuletzt geladene. Die Tests von dbt prüfen
die Form: eindeutige Schlüssel, keine leeren Spalten, 14 Tage im Fenster. Ob `n_trips` stimmt,
prüfen sie nicht. Übung 2 rechnet darum eine Zeile des Marts von Hand nach. Weicht sie ab, liegt
der Fehler fast immer in `int_service_dates`, in der Reihenfolge von Kalender und Ausnahmen.

<details>
<summary>Warum braucht die zweite Abfrage eine Unterabfrage?</summary>

BigQuery sortiert nicht nach einer Spalte, die nicht in der Gruppierung steht. Die Unterabfrage
rechnet darum zuerst `tag_nr` aus. `EXTRACT(DAYOFWEEK ...)` zählt ab Sonntag: Sonntag ist 1,
Montag ist 2. `MOD(... + 5, 7)` macht daraus Montag 0 bis Sonntag 6.

</details>

---

## 5. Der Workflow

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** Ein Workflow startet Ingest, Scan und Transformation in dieser Reihenfolge.
>   Transformiert wird nur, wenn der Scan besteht.
> - **Du machst:** `pipeline/workflow.yaml` lesen, den Service-Account `workflow-sa` mit seinen
>   Rollen anlegen, den Workflow `gtfs-pipeline` deployen und einmal starten.
> - **Wartezeit:** Der Lauf dauert rund sechs Minuten.

Bis jetzt startet der Zeitplan nur den Ingest. Den Scan und die Transformation startet jemand
von Hand. Der Workflow verbindet die drei Teile. Scheitert einer, hört der Workflow dort auf.

```mermaid
flowchart LR
  SCH(["Zeitplan<br/>Mo und Do 11:30<br/>Schritt 6"])
  subgraph W["Workflow gtfs-pipeline · läuft als workflow-sa"]
    RI["run_ingest<br/>Job ingest-gtfs · 179 s"]
    RQ["run_quality_scan<br/>startet trips-quality"]
    WS["wait_for_scan<br/>fragt alle 15 s · 153 s"]
    CG{"check_gate<br/>passed?"}
    RT["run_transform<br/>Job transform-gtfs · 45 s"]
  end
  M["marts.trips_per_route_day<br/>neu gebaut"]
  F["Execution FAILED<br/>Qualitätsschranke geschlossen"]
  M2["Mart behält die<br/>letzte gute Version"]
  AL["Alarm · E-Mail<br/>Schritt 7"]
  SCH -. startet .-> RI
  RI --> RQ --> WS --> CG
  CG -- "true" --> RT --> M
  CG -- "false" --> F
  F --> M2
  F -. Metrik .-> AL
  classDef ok fill:#dafbe1,stroke:#1a7f37,color:#1f2328
  classDef bad fill:#fff1e5,stroke:#bc4c00,color:#1f2328
  classDef plain fill:#f6f8fa,stroke:#8c959f,color:#1f2328
  class RI,RQ,WS,RT,SCH plain
  class M ok
  class F,M2,AL bad
  style W fill:none,stroke:#8c959f
```

| Schritt im Workflow | Was er tut | Im Testlauf |
|---|---|---|
| `run_ingest` | startet den Job `ingest-gtfs` und wartet auf sein Ende | 179 Sekunden |
| `run_quality_scan` | startet den Scan `trips-quality` | |
| `wait_for_scan` | fragt alle 15 Sekunden, ob der Scan fertig ist | 153 Sekunden, elf Abfragen |
| `check_gate` | die Qualitätsschranke: Sie liest `passed` aus dem Ergebnis des Scans. | |
| `run_transform` | startet den Job `transform-gtfs` und wartet auf sein Ende | 45 Sekunden |

Zusammen waren das 6 Minuten 17 Sekunden. Schliesst die Qualitätsschranke, läuft die
Transformation nicht, und der Mart behält die letzte gute Version. Dafür ist der Scan aus
Lektion 1 da.

`pipeline/workflow.yaml` liegt fertig im Repo. Projekt und Region liest der Workflow zur
Laufzeit aus seiner Umgebung, darum ist die Datei in jedem Projekt dieselbe.

**Zwei Arten von Identitäten**

| Identität | Wer sie anlegt | Wozu |
|---|---|---|
| `workflow-sa` | du, wie bei den Jobs | Der Workflow läuft als diese Identität. |
| Service Agent von Workflows | Google, nach dem Einschalten der API, aber mit Verzögerung | Mit diesem Konto arbeitet der Dienst Workflows in deinem Projekt. Der Prompt legt es ausdrücklich an, sonst kann der Deploy scheitern. |

**Die Rollen von `workflow-sa`**

| Rolle | Wo | Wofür |
|---|---|---|
| Cloud Run Invoker | Jobs `ingest-gtfs` und `transform-gtfs` | die Jobs starten |
| Cloud Run Viewer | Projekt | auf das Ende der Jobs warten. Das Warten läuft über eine Operation, die am Projekt hängt und nicht am Job. |
| Dataplex DataScan Editor | Scan `trips-quality` | den Scan starten und sein Ergebnis lesen. Dataplex kennt kein `add-iam-policy-binding`. Claude Code liest darum die Policy, ergänzt sie und schreibt sie zurück. |
| Logs Writer | Projekt | Logs schreiben |

Wie eng sich eine Rolle vergeben lässt, hängt vom Dienst ab: bei Cloud Run auf den einzelnen
Job, bei Dataplex auf den einzelnen Scan, bei Workflows nur auf das Projekt (Schritt 6).

**Prompt 1: den Workflow lesen**

```text
Lies pipeline/workflow.yaml und erkläre mir die Schritte in je einem Satz. Erkläre
besonders, was in check_gate passiert und was der Workflow zurückgibt. Ändere nichts.
```

Dieser Prompt führt keinen Befehl aus.

**Im Output von Claude Code**

| Frage | Das sollte Claude Code nennen |
|---|---|
| die Schritte | die fünf Zeilen der Tabelle oben, dazu `init` am Anfang und `done` am Ende |
| was in `check_gate` passiert | `SUCCEEDED` heisst nur, dass der Scan gelaufen ist. Ob die Regeln erfüllt sind, sagt `passed`. Fehlt `passed`, gilt es als `false`. Dann scheitert der Workflow mit "Qualitätsschranke geschlossen" und nennt die Regeln, die nicht bestanden haben. |
| was der Workflow zurückgibt | vier Werte: `ingest_execution`, `scan_job`, `passed` und `transform_execution` |

- **Stopp, wenn:** Claude Code die Datei ändern will.

**Prompt 2: Identität, Rollen, Deploy, erster Lauf**

```text
Aktiviere die APIs workflows und workflowexecutions. Lege dann den Service Agent für
Workflows an (gcloud beta services identity create). Lege einen Service-Account workflow-sa
an und warte, bis describe ihn zeigt. Rechte: Cloud Run Invoker auf den Jobs ingest-gtfs und
transform-gtfs, Cloud Run Viewer auf dem Projekt, Dataplex DataScan Editor auf dem Scan
trips-quality (per get-iam-policy, Datei ergänzen, set-iam-policy mit etag), Logs Writer auf
dem Projekt. Deploye dann pipeline/workflow.yaml als Workflow gtfs-pipeline in europe-west6
mit workflow-sa und call-log-level log-all-calls. Starte ihn einmal und warte auf das Ende,
das dauert etwa sechs Minuten. Zeige mir das Ergebnis.
```

**Befehle**

```bash
gcloud services enable workflows.googleapis.com workflowexecutions.googleapis.com

gcloud beta services identity create --service=workflows.googleapis.com

gcloud iam service-accounts create workflow-sa --display-name="Workflow gtfs-pipeline"

gcloud run jobs add-iam-policy-binding ingest-gtfs --region=europe-west6 \
  --member="serviceAccount:workflow-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com" \
  --role="roles/run.invoker"

gcloud run jobs add-iam-policy-binding transform-gtfs --region=europe-west6 \
  --member="serviceAccount:workflow-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com" \
  --role="roles/run.invoker"

gcloud projects add-iam-policy-binding daeng-KÜRZEL-XXXX \
  --member="serviceAccount:workflow-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com" \
  --role="roles/run.viewer"

gcloud dataplex datascans get-iam-policy trips-quality --location=europe-west6 \
  --format=json > /tmp/scan-policy.json
# Datei: workflow-sa mit roles/dataplex.dataScanEditor ergänzen, etag behalten
gcloud dataplex datascans set-iam-policy trips-quality /tmp/scan-policy.json \
  --location=europe-west6

gcloud projects add-iam-policy-binding daeng-KÜRZEL-XXXX \
  --member="serviceAccount:workflow-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com" \
  --role="roles/logging.logWriter"

gcloud workflows deploy gtfs-pipeline --source=pipeline/workflow.yaml \
  --location=europe-west6 \
  --service-account=workflow-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com \
  --call-log-level=log-all-calls

gcloud workflows run gtfs-pipeline --location=europe-west6
```

**Während du wartest:** [Workflows](https://console.cloud.google.com/workflows) →
`gtfs-pipeline`. Der Tab "Quelle" zeigt neben dem YAML ein Diagramm der Schritte, mit der
Schleife in `wait_for_scan` und der Verzweigung in `check_gate`. Öffne unter "Executions" die
laufende Execution: Du siehst die Schritte nacheinander, mit Dauer, und unter Logs jeden Aufruf.

**Im Output von Claude Code**

- **Muss vorkommen:** am Ende der Zustand `SUCCEEDED` und ein Ergebnis mit `"passed": true`,
  dazu die Namen der zwei Executions und des Scan-Laufs.
- **Darf abweichen:** Der Deploy scheitert mit `Workflows service agent does not exist`. Der
  Service Agent ist dann noch nicht bereit. Warte eine Minute und lass Claude Code den Deploy
  wiederholen.
- **Darf abweichen:** Der erste Lauf scheitert sofort in `run_ingest` mit
  `IAM permission denied for service account workflow-sa`. Die Rollen sind richtig, aber erst
  wenige Minuten alt, und IAM braucht bis zu sieben Minuten. Warte ein paar Minuten und lass
  Claude Code den Workflow nochmals starten. Ändere nichts.
- **Stopp, wenn:** `workflow-sa` eine Rolle bekommen soll, die nicht in der Tabelle steht, oder
  Cloud Run Invoker auf dem Projekt.

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] [Workflows](https://console.cloud.google.com/workflows) → `gtfs-pipeline` → Executions:
>   Die Execution ist erfolgreich.
> - [ ] [Cloud Run](https://console.cloud.google.com/run/jobs) → Jobs: Bei der neuesten
>   Execution von `ingest-gtfs` und von `transform-gtfs` steht "Ausgeführt von" `workflow-sa`.
> - [ ] Der Mart zeigt dieselbe Version wie in Schritt 4, falls der Publisher inzwischen nichts
>   veröffentlicht hat.

---

## 6. Der Zeitplan startet den Workflow

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** Der Zeitplan startet den Workflow und nicht mehr den Ingest-Job.
> - **Du machst:** einen neuen Zeitplan anlegen lassen und den alten selbst löschen.

| | nach Lektion 1 | ab jetzt |
|---|---|---|
| Zeitplan | `ingest-gtfs-schedule`, Montag und Donnerstag 11:00 | `gtfs-pipeline-schedule`, Montag und Donnerstag 11:30 |
| Er startet | den Job `ingest-gtfs` | den Workflow `gtfs-pipeline`. Der Workflow startet die zwei Jobs und den Scan. |
| Rollen von `scheduler-sa` | Cloud Run Invoker auf dem Job `ingest-gtfs` | zusätzlich Workflows Invoker auf dem Projekt |

Der alte Zeitplan muss weg, sonst läuft der Ingest zweimal.

**Prompt**

```text
scheduler-sa bekommt die Rolle Workflows Invoker auf dem Projekt, auf einem einzelnen
Workflow lässt sie sich nicht vergeben. Lege einen Scheduler-Job gtfs-pipeline-schedule in
europe-west6 an, Montag und Donnerstag 11:30 Europe/Zurich, der über die
Workflow-Executions-API eine Execution von gtfs-pipeline startet, OAuth mit scheduler-sa.
Zeige mir danach beide Scheduler-Jobs. Den alten lösche ich selbst.
```

**Befehle**

```bash
gcloud projects add-iam-policy-binding daeng-KÜRZEL-XXXX \
  --member="serviceAccount:scheduler-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com" \
  --role="roles/workflows.invoker"

gcloud scheduler jobs create http gtfs-pipeline-schedule --location=europe-west6 \
  --schedule="30 11 * * 1,4" --time-zone="Europe/Zurich" \
  --uri="https://workflowexecutions.googleapis.com/v1/projects/daeng-KÜRZEL-XXXX/locations/europe-west6/workflows/gtfs-pipeline/executions" \
  --http-method=POST \
  --oauth-service-account-email="scheduler-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com"
```

**Im Output von Claude Code**

- **Muss vorkommen:** `roles/workflows.invoker` für `scheduler-sa`, der neue Zeitplan
  `gtfs-pipeline-schedule` mit `30 11 * * 1,4`, und am Ende beide Zeitpläne in einer Liste.
- **Stopp, wenn:** Claude Code den alten Zeitplan selbst löschen will, etwa mit `--quiet`.

**Selbst tippen**

Im zweiten Terminal, nachdem Claude Code beide Zeitpläne gezeigt hat. Claude Code führt diesen
Befehl nicht aus: gcloud fragt vor dem Löschen nach, und Claude Code darf diese Frage laut
`CLAUDE.md` nicht umgehen.

```bash
gcloud scheduler jobs delete ingest-gtfs-schedule --location=europe-west6
```

gcloud fragt `Do you want to continue (Y/n)?`. Du tippst `Y`.

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] [Cloud Scheduler](https://console.cloud.google.com/cloudscheduler): genau ein Zeitplan,
>   `gtfs-pipeline-schedule`. Als nächste Ausführung steht der nächste Montag oder Donnerstag um
>   11:30.
> - [ ] Sein Ziel ist eine Adresse von `workflowexecutions.googleapis.com`, die auf
>   `gtfs-pipeline/executions` endet.

---

## 7. Der Alarm

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** Du bekommst eine E-Mail, wenn ein Job oder der Workflow scheitert.
> - **Du machst:** einen Kanal und die Alarmrichtlinie anlegen und danach den Ingest absichtlich
>   scheitern lassen.
> - **Wartezeit:** etwa fünf Minuten vom Fehlschlag bis zur E-Mail.

Scheitert die Pipeline, ohne dass es jemand merkt, zeigt der Mart wochenlang alte Zahlen.
`pipeline/alert-policy.yaml` beschreibt darum eine Alarmrichtlinie mit zwei Bedingungen:

| Bedingung | Sie trifft zu, wenn |
|---|---|
| "Cloud-Run-Job fehlgeschlagen" | in den letzten fünf Minuten mindestens eine Execution eines Jobs gescheitert ist |
| "Workflow fehlgeschlagen" | in den letzten fünf Minuten mindestens eine Execution des Workflows gescheitert ist |

Beide Bedingungen lesen Metriken, die Google von selbst zählt. Niemand durchsucht dafür
Logtexte. Die Richtlinie braucht einen Kanal, hier deine E-Mail-Adresse.

**Prompt 1: Kanal und Richtlinie**

```text
Lege einen E-Mail-Benachrichtigungskanal für Monitoring an, Adresse ist die meines aktiven
gcloud-Kontos. Setze seine ID in einer Kopie von pipeline/alert-policy.yaml für CHANNEL_ID
ein, nicht in der Datei im Repo, und lege die Richtlinie daraus an. Zeige mir die Richtlinie.
```

**Befehle**

```bash
gcloud beta monitoring channels create --display-name="E-Mail Kurs" \
  --type=email --channel-labels=email_address=KÜRZEL@zhaw.ch

gcloud alpha monitoring policies create --policy-from-file=/tmp/alert-policy.yaml
```

**Im Output von Claude Code**

- **Muss vorkommen:** ein Kanal vom Typ `email` mit deiner Adresse und die Richtlinie
  "gtfs-pipeline fehlgeschlagen" mit zwei Bedingungen.
- **Muss vorkommen:** Die ID des Kanals steht in der Kopie `/tmp/alert-policy.yaml`.
- **Stopp, wenn:** Claude Code die Datei `pipeline/alert-policy.yaml` im Repo ändert.

> [!WARNING]
> **Ab hier geht absichtlich etwas kaputt.**
> Prompt 2 startet den Ingest mit einer Adresse, die es nicht gibt. Die Execution scheitert, und
> du bekommst eine E-Mail. An den Daten ändert sich nichts.

**Prompt 2: ein Fehlschlag zum Test**

```text
Starte ingest-gtfs einmal mit SOURCE_URL=https://example.invalid/gtfs.zip, nur für diese
Execution, und warte. Erwartung: Die Execution scheitert innert Sekunden. Zeige mir die
letzte Zeile des Logs.
```

**Befehle**

```bash
gcloud run jobs execute ingest-gtfs --region europe-west6 --wait \
  --update-env-vars SOURCE_URL=https://example.invalid/gtfs.zip
```

**Im Output von Claude Code**

- **Muss vorkommen:** Die Execution scheitert nach etwa 15 Sekunden, und die letzte Zeile des
  Logs enthält `Failed to resolve 'example.invalid'`.
- **Darf abweichen:** Claude Code schlägt vor, die Adresse zu korrigieren. Lehne ab, der
  Fehlschlag ist gewollt.
- **Stopp, wenn:** Claude Code den Job dauerhaft ändern will.

| Wann | Was passiert | Wo du es siehst |
|---|---|---|
| sofort | Die Execution scheitert. | Cloud Run → Jobs → `ingest-gtfs` → Ausführungen |
| etwa fünf Minuten später | Monitoring öffnet einen Vorfall "gtfs-pipeline fehlgeschlagen", Bedingung "Cloud-Run-Job fehlgeschlagen", `job_name: ingest-gtfs`. Du bekommst eine E-Mail mit denselben Angaben und zwei Sätzen dazu, was zu tun ist. | [Monitoring](https://console.cloud.google.com/monitoring/alerting) → Alerting, und dein Postfach |
| später, im Testlauf nach ein paar Minuten | Der Vorfall schliesst sich von selbst. Repariert hast du nichts. | Alerting, mit "Show closed alerts" oben rechts |

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] Die E-Mail ist da. Sie nennt "gtfs-pipeline fehlgeschlagen" und `ingest-gtfs`.
> - [ ] Monitoring → Alerting zeigt den Vorfall, offen oder unter "Show closed alerts".

**Einordnung**

Monitoring weiss nicht, ob die Pipeline in Ordnung ist. Es weiss nur, ob die Bedingung der
Richtlinie gerade zutrifft. Ein gescheiterter Job ist ein Ereignis und kein Zustand:

| | Ereignis | Zustand |
|---|---|---|
| Beispiel | Eine Execution scheitert. | Die Festplatte ist voll. |
| Was die Metrik zeigt | einen Fehlschlag in diesen fünf Minuten, danach wieder null | einen Wert über der Schwelle, bis jemand handelt |
| Der Vorfall in Monitoring | schliesst sich von selbst | bleibt offen |
| "Geschlossen" heisst | Die Bedingung trifft nicht mehr zu. Repariert ist nichts. | Das Problem ist behoben. |

Monitoring ist darum der Rauchmelder und nicht das Ticket. Beim Schliessen schickt es
normalerweise eine zweite E-Mail, "Alert recovered". Sie wäre hier falsch, denn behoben ist
nichts. Die Richtlinie schaltet sie ab, mit `notificationPrompts: [OPENED]`. Es kommt eine
E-Mail pro Vorfall, beim Öffnen. Ob das Problem behoben ist, entscheidet, wer die E-Mail
bekommt.

<details>
<summary>Wie macht das ein Team?</summary>

Im Team geht die Meldung über einen Webhook-Kanal an ein Ticket- oder Bereitschaftssystem. Dort
schliesst ein Mensch das Ticket, unabhängig davon, was Monitoring über die Metrik sagt. Ein
Alarm, der in Monitoring offen bleibt, bis die Pipeline wieder läuft, braucht eine Bedingung,
die ein Zustand ist, zum Beispiel "keine erfolgreiche Execution seit fünf Tagen". Das gehört
nicht zu dieser Lektion.

</details>

---

## 8. Was jetzt läuft

Am Montag und am Donnerstag um 11:30 startet der Zeitplan den Workflow. Der Workflow holt den
neuen Fahrplan, legt ihn ab, lädt ihn, lässt ihn prüfen und baut die Antwort neu, wenn der Scan
besteht. Scheitert etwas, bekommst du eine E-Mail.

| In deinem Projekt | Zustand |
|---|---|
| Zeitplan `gtfs-pipeline-schedule` | startet am Montag und am Donnerstag um 11:30 den Workflow |
| Workflow `gtfs-pipeline` | Ingest, Scan, Qualitätsschranke, Transformation |
| Cloud-Run-Job `transform-gtfs` | baut `staging`, `intermediate` und `marts` aus der neuesten Version |
| `marts.trips_per_route_day` | die Antwort, bei jedem Lauf ersetzt |
| Alarmrichtlinie "gtfs-pipeline fehlgeschlagen" | eine E-Mail, wenn ein Job oder der Workflow scheitert |

**Wer was darf, neu seit Lektion 1**

| Identität | Rolle | Wo |
|---|---|---|
| `transform-sa` | BigQuery Data Editor, BigQuery Job User | Projekt |
| `workflow-sa` | Cloud Run Invoker | Jobs `ingest-gtfs` und `transform-gtfs` |
| `workflow-sa` | Cloud Run Viewer, Logs Writer | Projekt |
| `workflow-sa` | Dataplex DataScan Editor | Scan `trips-quality` |
| `scheduler-sa` | Workflows Invoker | Projekt |

Den ersten Lauf, bei dem niemand zusieht, findest du nach dem nächsten Montag oder Donnerstag
unter [Workflows](https://console.cloud.google.com/workflows) → `gtfs-pipeline` → Executions.
Der Mart trägt dann die neue Version.

Was es kostet, zeigt [Abrechnung](https://console.cloud.google.com/billing/reports) → Berichte,
gefiltert auf dein Projekt. Zwei Läufe pro Woche kosten je unter einem Rappen für Cloud Run und
BigQuery. Die Rohdaten im Bucket und in BigQuery kosten ein paar Rappen im Monat, und
Partitionen verfallen nach 90 Tagen. Das Guthaben reicht weit über das Semester hinaus. Lass
alles laufen, Lektion 3 und 4 bauen darauf auf.

**Was in der Industrie an denselben Stellen steht**

| Hier | Dort |
|---|---|
| dbt als Cloud-Run-Job | dbt Cloud, Dataform (das Gegenstück von Google Cloud) |
| Cloud Workflows mit Qualitätsschranke | Airflow, Dagster, Prefect. Airflow zeigt Lektion 5. |
| Dataplex-Scan als Qualitätsschranke | Great Expectations, Soda, Monte Carlo |
| Alarm auf zwei Metriken | PagerDuty, Opsgenie, dazu ein Dashboard |
| Mart ersetzt pro Lauf | Snapshots, langsam veränderliche Dimensionen |
| Rollen von Hand vergeben | Terraform, eine Rolle pro Zweck als Code. Auch das zeigt Lektion 5. |
| Spezifikation als Prompt | Issue, Pull Request, Review, CI ([SPEC-IM-TEAM.md](SPEC-IM-TEAM.md)) |

Die Ideen sind dieselben. Es ändert sich, wie viele Leute gleichzeitig an derselben Pipeline
arbeiten.

Lektion 3 setzt ein Sprachmodell als Funktion in diese Pipeline.

---

## Übungen

### Übung 1: nur eine Partition lesen

Die Spezifikation verlangt, dass die dbt-Modelle in `staging` mit dem Datum der Version als
festem Wert filtern und nicht mit einer Unterabfrage. Prüfe mit drei Dry runs auf
`raw.stop_times`, was das ausmacht. Ein Dry run kostet nichts. Lass Claude Code jeweils nur die
Bytes schätzen:

1. `SELECT COUNT(DISTINCT trip_id) FROM raw.stop_times`, ohne Filter. Wie viele Bytes?
2. Dieselbe Abfrage mit `WHERE _PARTITIONDATE = DATE '2026-10-14'`. Wie viele Bytes?
3. Dieselbe Abfrage mit
   `WHERE _PARTITIONDATE = (SELECT MAX(_PARTITIONDATE) FROM raw.feed_info)`. Wie viele Bytes?

<details>
<summary>Antworten</summary>

1. Die Bytes der Spalte `trip_id` über alle Partitionen. BigQuery liest jede Version.
2. Deutlich weniger, bei zwei Versionen etwa die Hälfte. BigQuery liest nur die Partition
   `20261014`.
3. Etwa so viel wie ohne Filter. Beim Planen kennt BigQuery das Ergebnis der Unterabfrage noch
   nicht und kann keine Partition weglassen. Das Makro `latest_version()` fragt die Version
   darum vorher ab und setzt sie als festen Wert in die dbt-Modelle ein.

</details>

### Übung 2: eine Zeile von Hand nachrechnen

Wähle aus dem Mart eine Zeile, also eine Linie und einen Tag, und merk dir `n_trips`.

1. Lass Claude Code dieselbe Zahl aus `staging.stg_trips` und `intermediate.int_service_dates`
   zählen, ohne den Mart zu lesen. Stimmt sie mit `n_trips` überein?
2. Lass Claude Code die Fahrten derselben Linie nur in `staging.stg_trips` zählen, ohne
   `int_service_dates`. Warum ist die Zahl viel grösser?

<details>
<summary>Antworten</summary>

1. Ja. Gezählt werden die Fahrten der Linie, deren Dienst an diesem Tag in `int_service_dates`
   steht. Genau das tut der Mart.
2. `stg_trips` enthält jede Fahrt der Linie aus dem ganzen Fahrplanjahr, an welchem Tag sie auch
   fährt. Erst `int_service_dates` sagt, welche Dienste an einem bestimmten Tag fahren.

</details>

---

## Wenn etwas schiefgeht

| Schritt | Symptom | Ursache | Was tun |
|---|---|---|---|
| 3 | dbt endet mit einem Fehler in deiner Fassung. | Die erzeugte Fassung weicht von der Spezifikation ab. | Kopiere die Musterlösung mit dem Befehl unter **Selbst tippen** in Schritt 3 und gib in Claude Code nochmals Prompt 2. |
| 4 | Übung 2 ergibt eine andere Zahl als der Mart, obwohl alle Tests bestehen. | fast immer `int_service_dates` | Lass Claude Code die Reihenfolge prüfen: zuerst der Kalender und die Ausnahmen vom Typ 1, dann die Ausnahmen vom Typ 2 abziehen. Und das Fenster: 14 Tage ab dem Datum der Version, dieses eingeschlossen. |
| 5 | Der Deploy des Workflows meldet `Workflows service agent does not exist`. | Die API ist eben erst eingeschaltet, und Google hat den Service Agent noch nicht angelegt. | Lass Claude Code `gcloud beta services identity create --service=workflows.googleapis.com` ausführen und den Deploy wiederholen. |
| 5 | Der Workflow scheitert sofort in `run_ingest` mit `IAM permission denied for service account workflow-sa` (AuthError). | Der Service Agent holt für `workflow-sa` ein Token, und das scheitert, bevor Cloud Run gefragt wird. Die Rollen sind richtig, aber wenige Minuten alt. IAM braucht bis zu sieben Minuten, bis neue Rollen überall gelten. | Ein paar Minuten warten. Dann lässt du Claude Code `gcloud workflows run gtfs-pipeline --location=europe-west6` wiederholen. Ändere nichts. |
| 5 | Der Workflow scheitert in `run_ingest` mit `Permission 'run.operations.get' denied`. | `workflow-sa` fehlt Cloud Run Viewer auf dem Projekt. | Der Ingest-Job läuft trotzdem zu Ende. Warte das ab. Dann lässt du Claude Code die Rolle vergeben und den Workflow nochmals starten. |
| 5, 6 | `Invalid choice: 'add-iam-policy-binding'` bei Dataplex oder Workflows | Diese Dienste kennen den Befehl nicht. | Dataplex: Claude Code liest die Policy, ergänzt sie und schreibt sie mit `set-iam-policy` zurück. Workflows: Die Rolle wird auf dem Projekt vergeben. Beides steht so in der Liste der Befehle. |
| 6 | `This prompt could not be answered because you are not in an interactive session` beim Löschen | Claude Code hat den Befehl zum Löschen selbst versucht, und gcloud kann dort nicht nachfragen. | Das ist erwartet. Führe den Befehl unter **Selbst tippen** im zweiten Terminal aus und tippe `Y`. |
| 7 | Nach zehn Minuten ist keine E-Mail da. | Der Kanal stimmt nicht, oder die Richtlinie hat die Metrik nicht gesehen. | Öffne Monitoring → Alerting. Steht der Vorfall dort, prüfst du die Adresse des Kanals. Steht er nicht dort, öffnest du die Richtlinie in der Console und prüfst die Bedingung. |
| alle | gcloud kennt einen Befehl nicht, den Claude Code erwartet, etwa für Metrik-Beschreibungen oder die Regionen von Workflows. | gcloud deckt nicht jede API ab. | Claude Code schlägt dann einen direkten Aufruf der API vor, mit `gcloud auth print-access-token` als kurzlebigem Schlüssel. Das ist übliche Praxis. |
| alle | Claude Code sagt, ein Befehl sei gesperrt, und nennt den Auto-Modus. | Der Auto-Modus lässt diesen Befehl nicht zu. Ein Fehler liegt nicht vor. | Den Befehl lesen, mit der Liste vergleichen und mit der `!`-Zeile ausführen, die Claude Code anbietet. Oder du gibst in Claude Code `/permissions` ein: Im Reiter "Recently denied" gibt `r` den Befehl von Hand frei. Sperrt der Auto-Modus dreimal hintereinander, pausiert er, und Claude Code fragt wieder vor jedem Befehl. |
| alle | Claude Code will etwas ausführen, das nicht in der Liste steht. | | Mit Esc unterbrechen oder nicht freigeben. Frag im Chat, warum. |
