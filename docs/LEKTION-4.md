# Lektion 4: Der Agent im Betrieb

> [!NOTE]
> **Am Ende dieser Lektion**
> - läuft in deinem Projekt ein Agent als Cloud-Run-Job `triage`. Er untersucht eine
>   gescheiterte Execution und darf nur lesen.
> - hast du drei Vorfälle ausgelöst, vom Agenten diagnostizieren lassen und selbst behoben.
> - startet der Workflow den Agenten von selbst, sobald er scheitert.
> - kannst du sagen, was bei einem Agenten das Modell entscheidet und was Code und IAM
>   festlegen.

## Worum es geht

Nach Lektion 3 laufen zwei Workflows: `gtfs-pipeline` zweimal pro Woche, `alerts-pipeline`
jeden Tag. Scheitert einer, kommt eine E-Mail mit dem Text `gtfs-pipeline fehlgeschlagen`.
Mehr steht nicht darin. Wer sie bekommt, öffnet die Console und sucht: die Execution, den
Fehlertext, die Logs des Jobs, den Scan, IAM, den letzten Lauf, der funktioniert hat. Nach
rund zwanzig Minuten ist klar, was los ist. Die Handgriffe sind jedes Mal dieselben.

Heute übernimmt ein Agent diese Suche. Ein Agent ist ein Sprachmodell mit Tools. Das Modell
entscheidet selbst, was es als Nächstes nachschaut, ruft dafür ein Tool auf, liest das
Ergebnis und entscheidet erneut, bis es genug weiss. In Lektion 3 war das Modell eine
Funktion: Ein Text ging hinein, Spalten kamen heraus, mit einem einzigen Aufruf. Heute hat es
zehn eigene Tools und das BigQuery-Tool aus Googles Agent Development Kit (ADK). Damit liest
es die Execution, die Logs eines Jobs, das Audit-Log, die Regeln des Scans und die Load-Jobs
einer Tabelle.

Die wichtigste Entscheidung der Lektion ist dieselbe wie in Lektion 3: Das Modell liest, der
Mensch entscheidet. Der Agent darf alles lesen und genau eine Zeile schreiben, mit seiner
Diagnose und einem Vorschlag. Er vergibt keine Rolle, deployt keinen Job und löscht nichts.
Der Grund ist der Preis eines Irrtums: Eine falsche Diagnose kostet eine Minute Lesen, eine
falsche Reparatur kostet einen Nachmittag.

Damit es etwas zu diagnostizieren gibt, löst du drei Vorfälle aus, wie sie im Betrieb
vorkommen: Jemand verschärft eine Regel, jemand deployt eine Codeänderung, jemand entfernt
eine Rolle. Jedes Mal scheitert die Pipeline, und der Agent schreibt eine Diagnose in eine
Tabelle. Du behebst die Vorfälle selbst und schliesst sie.

Nichts aus Lektion 1 bis 3 wird geändert. Der Workflow `gtfs-pipeline` wird einmal neu
deployt, aus einer neuen Datei, mit denselben Schritten und einem zusätzlichen Fehlerzweig.

## Der Ablauf

Die Pipeline braucht einige Minuten, bis ein Vorfall sichtbar wird. In dieser Zeit arbeitest
du am Agenten weiter. Darum laufen die Vorfälle und der Aufbau des Agenten nebeneinander.

| Schritt | Vorfall 1: Regel | Vorfall 2: Code | Vorfall 3: Rolle | Agent |
|---|---|---|---|---|
| 1 | auslösen | | | |
| 2 | Pipeline läuft | | | das Modell als Funktion testen |
| 3 | Pipeline läuft | | | Code lesen |
| 4 | Pipeline scheitert | | | deployen, Selbsttest |
| 5 | Diagnose | | | von Hand gestartet |
| 6a | reparieren | | | |
| 6b | | auslösen | | |
| 7 | | Pipeline läuft | | Tool Calls und Kosten lesen |
| 8 | | Diagnose | | von Hand gestartet |
| 9a | | | | in den Workflow einbauen |
| 9b | | | auslösen, Diagnose | startet von selbst |
| 10 | schliessen | reparieren, schliessen | reparieren, schliessen | |
| 11 | | | | Rückblick |

## Die Karte

```mermaid
flowchart LR
  subgraph R["Repo: lesen, deployen"]
    A1["agent/main.py, agent/tools.py<br/>lesen · Schritt 3"]
    A2["incidents/<br/>drei Vorfälle · Schritt 1, 6b, 9b"]
    A3["pipeline/workflow-gtfs-triage.yaml<br/>Schritt 9a"]
  end
  subgraph G["Dein Projekt"]
    W["Workflow gtfs-pipeline<br/>neu deployt, mit Fehlerzweig · Schritt 9a"]
    P["ingest-gtfs · trips-quality<br/>transform-gtfs · aus Lektion 1 und 2"]
    T["Cloud-Run-Job triage<br/>triage-sa · Schritt 4"]
    V["Gemini über Vertex AI<br/>Location eu"]
    O["ops.incidents, Views ops.v_incidents<br/>und ops.v_tool_calls · Schritt 5, 7, 8"]
    AL["Alarm aus Lektion 2<br/>E-Mail"]
    H["Du · Schritt 6a, 10"]
  end
  A1 --> T
  A3 --> W
  A2 -. machen kaputt .-> P
  W --> P
  W -. scheitert, startet .-> T
  W -. scheitert .-> AL
  T <-. fragt .-> V
  T -. liest .-> P
  T -. liest .-> W
  T --> O
  O --> H
  AL --> H
  H -. repariert, schliesst .-> P
```

## Bevor es losgeht

Voraussetzung ist der Stand nach Lektion 2: `gtfs-pipeline` läuft mit Qualitätsschranke,
`workflow-sa` existiert, der Alarm schickt E-Mails, und in `raw.trips` liegen mindestens zwei
Versionen. Aus Lektion 3 brauchst du nur die Verbindung `vertex-ai`, für einen einzigen
Aufruf in Schritt 2. Fehlt sie, legst du sie dort mit einem Prompt an. Wer Lektion 1 und 2
nicht gemacht hat, stellt den Stand mit [SCHNELLSTART.md](SCHNELLSTART.md) in einer Stunde
her.

Diese Befehle tippst du selbst, im Terminal, im Ordner `daeng-hs26-gcp`. Claude Code läuft
noch nicht.

```bash
git pull
gcloud auth login
gcloud auth application-default login
gcloud config get-value project
gcloud workflows executions list gtfs-pipeline --location=europe-west6 --limit=1
claude
```

`gcloud config get-value project` zeigt dein Projekt, und die Liste zeigt keine Execution im
Zustand `ACTIVE`. Erst dann startest du Claude Code.

Öffne danach ein zweites Terminal im selben Ordner. Ab jetzt gibt es zwei Arten von
Befehlen, und jeder Codeblock sagt mit seinem Titel, zu welcher er gehört.

| Titel über dem Codeblock | Wer führt die Befehle aus | Wo | Was du tust |
|---|---|---|---|
| **Befehle** | Claude Code, nach deinem Prompt | im ersten Terminal, in Claude Code | Du tippst nichts. Du vergleichst, was Claude Code vorschlägt, mit der Liste und gibst frei. |
| **Selbst tippen** | du | im zweiten Terminal | Du tippst oder kopierst die Befehle. Claude Code führt sie nicht aus, und kein Prompt verlangt sie. |

Eine Ausnahme steht jeweils unter **Darf abweichen**: Sperrt der Auto-Modus einen Befehl aus
**Befehle**, führst du ihn in Claude Code mit der `!`-Zeile aus, die es anbietet. Auch das
geschieht im ersten Terminal.

Heute tippst du an drei Stellen selbst:

| Schritt | Selbst tippen | Warum nicht Claude Code |
|---|---|---|
| 6b | `git diff ingest/main.py` | Du liest die Änderung selbst und lässt dir nicht davon berichten. |
| Übung 1 | ein `DELETE` mit `bq query` | Löschen ist in diesem Kurs deine Aufgabe. |
| Übung 3 | `gcloud storage buckets add-iam-policy-binding` | Claude Code gibt `triage-sa` laut `CLAUDE.md` keine Rolle, die nicht in `agent/README.md` steht. |

Das Repo hat neue Dateien (`agent/`, `incidents/`, `pipeline/workflow-gtfs-triage.yaml`) und
neue Zeilen in `CLAUDE.md` und `.claude/settings.json`. Dein `transform/` und deine Kopie
von `checks/trips_quality.yaml` mit deiner Projekt-ID bleiben vom `git pull` unberührt. Lief
Claude Code schon vor dem `git pull`, startest du es neu, damit es die neuen Regeln liest.

Eine der neuen Regeln betrifft den Ordner `incidents/`. Er enthält Befehle, die die Pipeline
absichtlich kaputt machen. Claude Code führt sie nur aus, wenn du es ausdrücklich verlangst,
und sagt vorher, was kaputtgeht. Heute verlangst du es dreimal.

### So ist jeder Schritt aufgebaut

| Block | Was er dir sagt |
|---|---|
| **In diesem Schritt** | das Ziel, was du tust, und ob du warten musst |
| **Ausgangslage** | was im Betrieb passiert ist, falls der Schritt einen Vorfall nachstellt |
| **Prompt** | was du in Claude Code einfügst |
| **Befehle** | was Claude Code auf den Prompt hin ausführt. Die Liste ist zum Vergleichen da, du tippst sie nicht. |
| **Selbst tippen** | was du selbst im zweiten Terminal eintippst. Claude Code führt diese Befehle nicht aus. |
| **Im Output von Claude Code** | was vorkommen muss, was abweichen darf, und wann du stoppst |
| **Selbst prüfen** | was du mit eigenen Augen siehst, bevor du weitergehst |
| **Einordnung** | was der Schritt zeigt |

Du arbeitest wie bisher: Prompt einfügen, jeden Befehl lesen und mit der Liste vergleichen,
freigeben. Claude Code fasst am Ende zusammen, was es getan hat, und eine Zusammenfassung
kann falsch sein. Darum endet jeder Schritt mit **Selbst prüfen**.

---

## 1. Vorfall 1 auslösen: die Regel

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** Der erste Vorfall läuft schon, während du den Agenten aufbaust.
> - **Du machst:** die Schwelle einer Regel im Scan verschärfen und die Pipeline starten.
> - **Wartezeit:** Die Pipeline scheitert nach sechs bis sieben Minuten. Du wartest nicht
>   darauf und machst mit Schritt 2 weiter.

**Ausgangslage**

Ein Kollege findet die Untergrenze von einer Million Zeilen zu lax. Die Console zeigt für
`raw.trips` gut fünf Millionen Zeilen, also setzt er die Schwelle auf drei Millionen. Er
übersieht, dass die Regel pro Version zählt und nicht pro Tabelle. Eine Version hat 2.6
Millionen Zeilen, damit fällt ab jetzt jede Lieferung durch. Er merkt es nicht, weil der Scan
erst beim nächsten Lauf der Pipeline läuft.

Du spielst den Kollegen. Du arbeitest mit einer Kopie der Regeldatei in `/tmp`. Die Datei im
Repo bleibt unverändert, du brauchst sie in Schritt 6a zum Zurückstellen.

> [!WARNING]
> **Ab hier geht absichtlich etwas kaputt.** Die Befehle stammen aus `incidents/README.md`,
> Abschnitt B. Claude Code führt sie nur aus, weil dein Prompt es ausdrücklich verlangt.

**Prompt**

```text
Lies incidents/README.md, Abschnitt B, und erkläre mir in zwei Sätzen, was passieren wird.
Dann: Erzeuge aus checks/trips_quality.yaml eine Kopie in /tmp, in der die Schwelle der
Regel min-one-million-rows-per-version 3000000 statt 1000000 ist, und ändere die Datei im
Repo nicht. Aktualisiere den Scan trips-quality mit dieser Kopie. Starte dann gtfs-pipeline,
ohne auf das Ende zu warten (gcloud workflows execute), und zeige mir die ID der
Execution.
```

**Befehle**

```bash
sed 's/< 1000000/< 3000000/' checks/trips_quality.yaml > /tmp/trips_quality_3m.yaml

gcloud dataplex datascans update data-quality trips-quality --location=europe-west6 \
  --data-quality-spec-file=/tmp/trips_quality_3m.yaml

gcloud workflows execute gtfs-pipeline --location=europe-west6
```

**Im Output von Claude Code**

- **Muss vorkommen:** zwei Sätze dazu, was passieren wird, bevor der erste Befehl läuft, und
  am Ende die ID der gestarteten Execution.
- **Darf abweichen:** Claude Code merkt vielleicht an, dass die Regel jetzt für alle
  Versionen scheitert und nicht nur für eine. Das stimmt. Der Agent stellt in Schritt 5
  dasselbe fest.
- **Stopp, wenn:** Claude Code die Datei `checks/trips_quality.yaml` im Repo ändern will.
  Die neue Schwelle gehört nur in die Kopie in `/tmp`.

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] [BigQuery](https://console.cloud.google.com/bigquery) → `raw` → `trips` → Tab
>   **Data Quality** → Scan `trips-quality`: Die Regel `min-one-million-rows-per-version`
>   zeigt im SQL `< 3000000`.
> - [ ] [Workflows](https://console.cloud.google.com/workflows) → `gtfs-pipeline`: Eine
>   Execution ist `ACTIVE`, im Schritt `run_ingest`.

Weiter mit Schritt 2. Die Pipeline arbeitet in der Zwischenzeit.

---

## 2. Das Modell als Funktion

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** sehen, wie weit ein einzelner Modellaufruf ohne Tools bei einer Diagnose kommt.
> - **Du machst:** dem Modell den Fehlertext geben und nach Kategorie, Ursache und Massnahme
>   fragen, mit `AI.GENERATE` wie in Lektion 3.

Der Fehlertext stammt aus dem Schritt `check_gate` des Workflows. So wird er in einigen
Minuten in deiner Execution stehen. Du gibst ihn als Text in die Abfrage und musst nicht auf
die Pipeline warten.

<details>
<summary><b>Nur falls die Verbindung <code>vertex-ai</code> fehlt</b> (du hast Lektion 3
nicht gemacht): zuerst dieser Prompt</summary>

```text
Aktiviere die APIs bigqueryconnection und aiplatform. Lege in BigQuery eine Verbindung
vertex-ai vom Typ Cloud Resource in europe-west6 an, zeige mir ihren Service-Account und gib
ihm auf dem Projekt die Rolle roles/aiplatform.user, sonst nichts. Das Recht braucht zwei
bis drei Minuten.
```

</details>

**Prompt**

```text
Rufe AI.GENERATE einmal auf, ohne Tabelle, auf diesen Text als Literal: "Qualitätsschranke
geschlossen. Scan-Job projects/PROJEKT/locations/europe-west6/dataScans/trips-quality/jobs/7a1,
Zustand SUCCEEDED, nicht bestandene Regeln: ["min-one-million-rows-per-version"]". Der Prompt
sagt dem Modell, dass es Betriebsingenieur einer Datenpipeline ist, in der ein Cloud Workflow
Daten lädt, mit einem Dataplex-Scan prüft und transformiert, und dass es zu dieser Meldung
Kategorie, Ursache und Massnahme nennen soll. Verbindung vertex-ai, Endpunkt die URL der
EU-Multiregion für gemini-3.8-flash, Temperatur 0, output_schema mit category STRING (enum
Konfigurationsfehler, Code-Änderung, Regel zu streng, Berechtigung, Daten geändert, unklar),
cause STRING und proposed_fix STRING. Zeige mir die drei Spalten und status.
```

**Befehle**

Claude Code baut aus dem Prompt eine Abfrage und führt sie mit `bq query` aus. Im Kern sieht
sie so aus:

```sql
SELECT g.category, g.cause, g.proposed_fix, g.status
FROM UNNEST([AI.GENERATE(
  ('Du bist Betriebsingenieur einer Datenpipeline. Ein Cloud Workflow lädt Daten nach ',
   'BigQuery, prüft sie mit einem Dataplex-Scan und transformiert sie. Eine Execution ist ',
   'mit dieser Meldung gescheitert. Nenne Kategorie, Ursache und Massnahme.\nMeldung: ',
   'Qualitätsschranke geschlossen. Scan-Job projects/daeng-KÜRZEL-XXXX/locations/europe-west6/dataScans/trips-quality/jobs/7a1, ',
   'Zustand SUCCEEDED, nicht bestandene Regeln: ["min-one-million-rows-per-version"]'),
  connection_id => 'daeng-KÜRZEL-XXXX.europe-west6.vertex-ai',
  endpoint => 'https://aiplatform.eu.rep.googleapis.com/v1/projects/daeng-KÜRZEL-XXXX/locations/eu/publishers/google/models/gemini-3.8-flash',
  model_params => JSON '{"generation_config": {"temperature": 0}}',
  output_schema => """
    category STRING NOT NULL OPTIONS(`enum` = ['Konfigurationsfehler', 'Code-Änderung', 'Regel zu streng', 'Berechtigung', 'Daten geändert', 'unklar']),
    cause STRING NOT NULL,
    proposed_fix STRING NOT NULL
  """
)]) AS g
```

**Im Output von Claude Code**

- **Muss vorkommen:** eine Zeile mit `category`, `cause` und `proposed_fix`. Die Spalte
  `status` ist leer.
- **Darf abweichen:** die Kategorie. Meist ist es `Daten geändert` ("die Lieferung hatte
  weniger als eine Million Zeilen") oder `unklar`, manchmal `Regel zu streng`.
- **Stopp, wenn:** Claude Code ein `CREATE MODEL` vorschlägt oder ein anderes Modell als
  `gemini-3.8-flash` nimmt.

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] Im Ergebnis steht eine Zeile mit den drei Spalten, und `status` ist leer.
> - [ ] Du hast `cause` selbst gelesen und kannst sagen, worauf das Modell die Ursache stützt.

**Einordnung**

Alle drei Kategorien sind aus dem Text heraus vertretbar. Im Text steht, welche Regel
gescheitert ist. Ob die Lieferung zu klein war oder die Schwelle zu hoch, steht an anderen
Stellen.

| | Funktion (dieser Schritt) | Agent (ab Schritt 5) |
|---|---|---|
| Das Modell bekommt | den Fehlertext | die Execution-ID und Tools |
| Das Modell kennt | den Namen der gescheiterten Regel | dazu alles, was es nachliest: Scan-Historie, Audit-Log, Zeilen pro Partition |
| Offen bleibt | ob die Lieferung zu klein oder die Schwelle zu hoch war | nichts davon |

Meist nimmt das Modell den Namen der Regel wörtlich und schliesst auf eine zu kleine
Lieferung. Der Name sagt "eine Million", die Regel prüft seit Schritt 1 auf drei Millionen.
Um das zu bemerken, muss das Modell nachsehen können. Dafür braucht es Tools.

---

## 3. Der Aufbau des Agenten

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** die Teile kennen, aus denen ein Agent besteht, und wissen, wo sein Zugriff
>   endet.
> - **Du machst:** den Code des Agenten mit Claude Code lesen. Du änderst nichts.

Den Agenten erzeugst du nicht aus einer Spezifikation wie die dbt-Modelle in Lektion 2 und 3.
Er liegt fertig im Repo, in `agent/main.py` und `agent/tools.py`.

![Aufbau des Triage-Agenten](img/lektion-4-schritt-3-agent.svg)

| Teil | Im Code | Was du dazu wissen musst |
|---|---|---|
| Modell | `MODEL`, Standard `gemini-3.8-flash` | Es wählt in jeder Runde den nächsten Tool Call oder füllt die Diagnose aus. |
| Instruction | `INSTRUCTION` in `main.py` | Sie beschreibt das Vorgehen, wie ein Mensch einen Vorfall untersucht. Sie nennt keinen der Vorfälle von heute. |
| Tools | `tools.py`, dazu das BigQuery-Tool von ADK | Ein Tool ist eine Python-Funktion. Das Modell liest ihren Docstring und entscheidet selbst, wann es sie aufruft. Darum sind die Docstrings auf Deutsch und sagen genau, was zurückkommt. |
| Loop | `LlmAgent` und `InMemoryRunner` von ADK | Den Loop schreibt niemand von Hand, ADK führt ihn aus. Er endet nach höchstens 30 Modellaufrufen oder 10 Minuten. |
| Output-Schema | Klasse `Diagnose` | Es legt die Felder und die erlaubten Werte fest: sechs Kategorien, Fakten getrennt von Schlussfolgerungen. |

Das BigQuery-Tool bringt ADK mit. Es läuft mit Schreibsperre (`WriteMode.BLOCKED`) und einer
Obergrenze von einem Gigabyte pro Abfrage. Ein `SELECT` geht, ein `DELETE` nicht, eine teure
Abfrage auch nicht.

Für die zehn eigenen Tools gelten drei Regeln. Sie stehen oben in `tools.py`.

| Regel | Was sie bedeutet | Beispiel |
|---|---|---|
| Nur bekannte Ressourcen | Projekt, Workflow, Scan und die erlaubten Jobs stehen in der Konfiguration des Jobs. Das Modell wählt aus dieser Liste. | `get_job("ingest-gtfs")` liefert den Job. `get_job("prod-db")` meldet `Unbekannter Job`. |
| Knappe Antworten | Felder statt Rohtext, mit festen Obergrenzen: 5 Executions, 40 Logzeilen, 20 Audit-Einträge. | Jede Antwort geht in jeden weiteren Modellaufruf mit. Bei 5 KB pro Antwort schickt der achte Aufruf schon rund 40 KB. |
| Kein Absturz | Ein Fehler im Tool kommt als Ergebnis zurück und nicht als Exception. | Das Modell erhält `{"status": "ERROR", "error": "403 …"}` und kann ein anderes Tool versuchen. |

**Prompt**

```text
Lies agent/main.py, agent/tools.py und agent/SPEC.md. Erkläre mir in je einem Satz: was die
Klasse Diagnose festlegt, was in INSTRUCTION steht und was absichtlich nicht, welche Tools
der Agent hat (die eigenen und die von ADK) und was keines davon kann, wer die Zeile in
ops.incidents schreibt, und was MAX_LLM_CALLS begrenzt. Ändere nichts.
```

**Im Output von Claude Code**

| Frage | Das sollte Claude Code nennen |
|---|---|
| Klasse `Diagnose` | sechs Kategorien, Fakten getrennt von Schlussfolgerungen |
| `INSTRUCTION` | ein Vorgehen in fünf Schritten und zwei Standardabfragen. Kein Vorfall, keine Ursache. |
| Tools | zehn eigene für Workflow, Jobs, Logs, Audit-Log, Scan, Builds und Load-Jobs, dazu das BigQuery-Tool. Keines ändert etwas. |
| Zeile in `ops.incidents` | Das Programm schreibt sie, mit `write_row`. Das Modell schreibt nichts. |
| `MAX_LLM_CALLS` | höchstens 30 Modellaufrufe. Die Grenze schützt vor einem endlosen Loop. Die Kosten begrenzen die Tools mit ihren knappen Antworten. |

- **Stopp, wenn:** Claude Code eine Datei ändern will.

Nach zwei Eigenschaften fragt der Prompt nicht:

- **Zeitbudget.** Nach zehn Minuten bricht der Job die Suche ab und schreibt trotzdem eine
  Zeile, mit Kategorie `unklar` und dem, was er bis dahin gelesen hat. Der Agent endet nie
  ohne Zeile.
- **Spalte `tool_calls`.** Zu jeder Diagnose speichert der Job, welche Tools der Agent in
  welcher Reihenfolge aufgerufen hat, mit Argumenten und dem Anfang jeder Antwort. So lässt
  sich jeder Satz der Diagnose auf etwas zurückführen, das der Agent gelesen hat. Schritt 7
  nutzt diese Spalte.

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] Claude Code hat die fünf Antworten aus der Tabelle genannt.
> - [ ] Öffne `agent/tools.py` und suche am Ende der Datei die Liste `ALL`. Sie enthält zehn
>   Tools, und keines davon schreibt, deployt, startet oder löscht.

---

## 4. Den Agenten deployen

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** Der Agent läuft als Cloud-Run-Job `triage`, mit einer eigenen Identität, die
>   fast nur lesen darf.
> - **Du machst:** das Dataset `ops` und den Service-Account `triage-sa` anlegen, Rollen
>   vergeben, deployen, den Selbsttest starten.
> - **Wartezeit:** Der Build dauert drei bis fünf Minuten.

Der Agent läuft als Cloud-Run-Job, wie der Ingest und der Transform. Das Dataset `ops` legst
du an. Die Tabelle darin legt der Job beim ersten Lauf selbst an.

**Welche Rolle wofür**

| Rolle | Wo | Wofür | Zeile im Selbsttest |
|---|---|---|---|
| Workflows Viewer | Projekt | den Workflow und seine Executions lesen | `get_workflow`, `get_workflow_execution`, `list_workflow_executions` |
| Cloud Run Viewer | Projekt | die Jobs und ihre Executions lesen | `get_job`, `list_job_executions` |
| Logs Viewer | Projekt | Logzeilen und Audit-Log lesen | `get_execution_log`, `get_admin_activity` |
| Dataplex DataScan DataViewer | Projekt | Regeln und Ergebnisse des Scans lesen | `get_datascan` |
| Cloud Build Viewer | Projekt | sehen, wann wer welchen Job deployt hat | `list_builds` |
| BigQuery Job User | Projekt | Abfragen ausführen | `bigquery PARTITIONS`, `bigquery JOBS_BY_PROJECT` |
| BigQuery Metadata Viewer | Projekt | Tabellen und Partitionen mit Zeilenzahlen sehen, ohne die Zeilen selbst | `bigquery PARTITIONS`, `bigquery JOBS_BY_PROJECT` |
| BigQuery Resource Viewer | Projekt | die Load-Jobs anderer Konten sehen | `get_load_jobs` |
| Agent Platform User | Projekt | Gemini aufrufen | keine, zeigt sich erst bei der ersten Triage |
| BigQuery Data Editor | nur Dataset `ops` | die Tabelle `ops.incidents` anlegen und eine Zeile schreiben | `ops.incidents` |

Auf dem Dataset `raw` bekommt `triage-sa` keine Rolle. Der Agent sieht, dass eine Partition
5.2 Millionen Zeilen hat, aber keine einzige dieser Zeilen. Für eine Diagnose reicht das.

<details>
<summary>Warum braucht <code>triage-sa</code> die Rolle Agent Platform User? Der Unterschied
zu Lektion 3</summary>

In Lektion 3 rief BigQuery das Modell auf, mit der Identität der Verbindung `vertex-ai`. Hier
ruft der Job das Modell selbst auf, mit seiner eigenen Identität, über Vertex AI in der
Location `eu`. Darum braucht `triage-sa` die Rolle Agent Platform User, und darum steht in
der Umgebung des Jobs `GOOGLE_CLOUD_LOCATION=eu`.

</details>

**Prompt 1: Identität und Rollen**

```text
Lege das Dataset ops in europe-west6 an. Lege einen Service-Account triage-sa an und warte,
bis describe ihn zeigt. Lies agent/README.md und gib triage-sa genau die Rollen aus der
Tabelle dort: die neun Rollen auf dem Projekt, und auf dem Dataset ops die Rolle BigQuery
Data Editor (Datasets haben kein add-iam-policy-binding: bq show nach einer Datei, access
ergänzen, bq update --source). Keine Rolle auf dem Dataset raw.
```

**Befehle**

```bash
bq mk --location=europe-west6 ops

gcloud iam service-accounts create triage-sa --display-name="Triage-Agent"

gcloud iam service-accounts describe \
  triage-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com

for role in roles/workflows.viewer roles/run.viewer roles/logging.viewer \
  roles/dataplex.dataScanDataViewer roles/cloudbuild.builds.viewer \
  roles/bigquery.jobUser roles/bigquery.metadataViewer roles/bigquery.resourceViewer \
  roles/aiplatform.user; do
  gcloud projects add-iam-policy-binding daeng-KÜRZEL-XXXX \
    --member="serviceAccount:triage-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com" \
    --role="$role"
done

bq show --format=prettyjson daeng-KÜRZEL-XXXX:ops > /tmp/ops-dataset.json
# Claude Code ergänzt in dieser Datei unter access den Eintrag
# {"role": "WRITER", "userByEmail": "triage-sa@..."}
bq update --source /tmp/ops-dataset.json daeng-KÜRZEL-XXXX:ops
```

**Im Output von Claude Code**

- **Muss vorkommen:** die Adresse `triage-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com`,
  neun Rollen auf dem Projekt, und in der Datei für `ops` ein neuer Eintrag mit
  `"role": "WRITER"` für `triage-sa`.
- **Darf abweichen:** Claude Code vergibt die neun Rollen in einer Schleife wie oben oder
  mit neun einzelnen Befehlen. Lies in beiden Fällen jede Rolle.
- **Stopp, wenn:** eine Rolle vorkommt, die nicht in der Tabelle steht, oder irgendeine Rolle
  auf `raw`.

<details>
<summary>Warum drei Befehle für das Dataset?</summary>

Für Datasets gibt es kein `add-iam-policy-binding`. Darum derselbe Dreischritt wie bei der
Scan-Policy in Lektion 2: die Rechte in eine Datei lesen, die Datei ergänzen, zurückschreiben.
`WRITER` in der Datei entspricht der Rolle BigQuery Data Editor.

</details>

**Prompt 2: Deploy**

```text
Deploye agent/ als Cloud-Run-Job triage in europe-west6 mit triage-sa, 1 GiB Speicher, 1 CPU,
Task-Timeout 15 Minuten, keine Wiederholungen, und den Umgebungsvariablen
GOOGLE_CLOUD_PROJECT (meine Projekt-ID), GOOGLE_CLOUD_LOCATION=eu und
GOOGLE_GENAI_USE_VERTEXAI=1.
```

**Befehle**

```bash
gcloud run jobs deploy triage --source agent --region europe-west6 \
  --service-account=triage-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com \
  --set-env-vars=GOOGLE_CLOUD_PROJECT=daeng-KÜRZEL-XXXX,GOOGLE_CLOUD_LOCATION=eu,GOOGLE_GENAI_USE_VERTEXAI=1 \
  --memory=1Gi --cpu=1 --task-timeout=15m --max-retries=0
```

**Während du wartest:** Der Build dauert drei bis fünf Minuten. Das Image ist grösser als
beim Ingest, weil ADK viele Pakete mitbringt. Sieh in dieser Zeit in
[IAM](https://console.cloud.google.com/iam-admin/iam) nach: `triage-sa` hat neun Rollen.

**Im Output von Claude Code**

- **Muss vorkommen:** ein Build, und danach der Job `triage` in `europe-west6` mit
  `triage-sa` und den drei Umgebungsvariablen.
- **Darf abweichen:** Der Auto-Modus sperrt den Deploy. Dann führst du den Befehl mit der
  `!`-Zeile aus, die Claude Code anbietet.
- **Stopp, wenn:** der Befehl `gcloud run deploy` ohne `jobs` lautet (das wäre ein Dienst
  mit einer Adresse), oder `--max-retries=0` fehlt. Scheitert eine Triage, soll Cloud Run
  sie nicht wiederholen, denn jede Wiederholung kostet Modellaufrufe.

**Prompt 3: Selbsttest**

```text
Starte den Job triage einmal mit dem Argument --selftest und warte. Zeige mir dann alle
Logzeilen dieser Execution, die mit SELFTEST beginnen.
```

**Befehle**

```bash
gcloud run jobs execute triage --region europe-west6 --wait --args=--selftest

gcloud logging read 'resource.type="cloud_run_job" AND resource.labels.job_name="triage" AND textPayload:"SELFTEST"' \
  --limit=20 --order=asc --format="value(textPayload)"
```

Der Selbsttest ruft jedes Tool einmal auf, unter der Identität des Jobs. Dazu führt er zwei
Abfragen auf `INFORMATION_SCHEMA` aus und legt die Tabelle `ops.incidents` an. So zeigen
sich fehlende Rollen, bevor der Agent den ersten Vorfall untersucht.

**Im Output von Claude Code**

- **Muss vorkommen:** rund 15 Zeilen, die mit `SELFTEST` beginnen. Jede enthält `OK`.
- **Stopp, wenn:** eine Zeile `ERROR` enthält. Bei `403` fehlt eine Rolle. Die Zeile nennt
  das Tool, die Tabelle oben nennt die Rolle dazu.

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] [Cloud Run → Jobs](https://console.cloud.google.com/run/jobs) → `triage`: eine
>   Execution, grün, "Ausgeführt von" ist dein Konto.
> - [ ] [BigQuery](https://console.cloud.google.com/bigquery) → `ops` → `incidents`: 19
>   Spalten, 0 Zeilen.
> - [ ] [BigQuery](https://console.cloud.google.com/bigquery) → Dataset `ops` → Freigabe
>   (englisch Sharing) → Berechtigungen: `triage-sa` ist BigQuery Data Editor. Auf `raw`
>   kommt `triage-sa` nicht vor.

---

## 5. Vorfall 1: die Diagnose

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** Der Agent untersucht die gescheiterte Execution aus Schritt 1 und schreibt seine
>   erste Diagnose.
> - **Du machst:** die ID der Execution holen, den Job `triage` damit starten, zwei Views
>   anlegen, die Diagnose lesen.
> - **Wartezeit:** Die Triage dauert zwei bis drei Minuten.

Die Execution aus Schritt 1 ist inzwischen gescheitert, im Schritt `check_gate`. Der Agent
bekommt nur ihre ID. Den Fehlertext und alles Weitere liest er selbst.

**Prompt 1: die Execution**

```text
Zeige mir die letzte Execution von gtfs-pipeline: Zustand, Beginn, Ende, und den Fehlertext.
```

**Befehle**

```bash
gcloud workflows executions list gtfs-pipeline --location=europe-west6 --limit=1

gcloud workflows executions describe EXECUTION-ID --workflow=gtfs-pipeline \
  --location=europe-west6
```

**Im Output von Claude Code**

- **Muss vorkommen:** der Zustand `FAILED` und ein Fehlertext, der mit
  `Qualitätsschranke geschlossen` beginnt und die Regel `min-one-million-rows-per-version`
  nennt. Die ID der Execution steht am Ende von `name`, nach `executions/`.
- **Darf abweichen:** Der Zustand ist noch `ACTIVE`. Dann warte zwei Minuten und frag
  nochmals.

**Prompt 2: die Triage**

```text
Starte den Job triage mit der ID dieser Execution als einzigem Argument und warte.
```

**Befehle**

```bash
gcloud run jobs execute triage --region europe-west6 --wait --args=EXECUTION-ID
```

**Während du wartest:** Die Triage dauert zwei bis drei Minuten. Zehn bis zwanzig Sekunden
davon sind Kaltstart, der Rest hängt vom Modell ab, das zwischen fünf und zwanzig Sekunden
pro Aufruf braucht. Öffne [Cloud Run → Jobs](https://console.cloud.google.com/run/jobs) →
`triage` → die zweite Execution → Logs. Pro Tool Call erscheint eine Zeile `TOOL`, pro
Modellaufruf eine Zeile `MODELL` mit der Dauer, am Ende der Bericht:

```text
TOOL get_workflow_execution {"execution_id": ...}
TOOL get_datascan {}
TOOL get_admin_activity {"resource": "trips-quality", ...}
MODELL Aufruf 4: 8 s
```

**Im Output von Claude Code**

- **Muss vorkommen:** Die Execution von `triage` endet erfolgreich.
- **Darf abweichen:** Claude Code holt den Bericht aus dem Log und fasst ihn zusammen. Lies
  die Diagnose trotzdem selbst, mit Prompt 3.

Die Zeile in `ops.incidents` hat 19 Spalten. Drei davon sind Listen, eine ist JSON. Zum
Lesen legst du zwei Views an. Die Definitionen liegen in `agent/views/`.

| View | Was sie zeigt |
|---|---|
| `ops.v_incidents` | eine Zeile pro Vorfall. Die drei Listen stehen als Text da, ein Eintrag pro Zeile. |
| `ops.v_tool_calls` | einen Tool Call pro Zeile, in der Reihenfolge des Agenten |

Die Spalten heissen wie in `ops.incidents`. Der Job kennt die Views nicht, sie sind nur für
dich.

**Prompt 3: die Diagnose lesen**

```text
Lege die zwei Views aus agent/views/v_incidents.sql und agent/views/v_tool_calls.sql an.
Zeige mir dann aus ops.v_incidents die Zeile zu dieser Execution: category, confidence,
what_happened, cause, proposed_fix, und facts, inferences und where_to_look je als Zeilen.
```

**Befehle**

```bash
bq query --use_legacy_sql=false < agent/views/v_incidents.sql
bq query --use_legacy_sql=false < agent/views/v_tool_calls.sql

bq query --use_legacy_sql=false \
  "SELECT category, confidence, what_happened, cause, proposed_fix, facts, inferences,
          where_to_look
   FROM ops.v_incidents WHERE workflow_execution = 'EXECUTION-ID'"
```

**In der Diagnose des Agenten**

| Spalte | Das sollte der Agent finden |
|---|---|
| `category` | `Regel zu streng` |
| `confidence` | `hoch` |
| `inferences` | Die Daten haben sich nicht geändert. Die Schwelle liegt jetzt über der üblichen Zeilenzahl einer Version, darum fällt jede Version durch. |
| `proposed_fix` | die Regel auf die vorige Schwelle zurückstellen, dann den Workflow einmal laufen lassen |

In `facts` steht hinter jedem Fakt das Tool, mit dem der Agent ihn gelesen hat:

| Fakt | Tool |
|---|---|
| Die Execution scheiterte in `check_gate`, an der Regel `min-one-million-rows-per-version`. | `get_workflow_execution` |
| Die Regel prüft `COUNT(*) < 3000000` pro Partition. Sie scheitert für alle Partitionen, nicht nur für eine. | `get_datascan` |
| Die Partitionen haben je rund 2.6 Millionen Zeilen, wie in früheren Läufen. | `execute_sql` auf `PARTITIONS` |
| Dein Konto hat den Scan vor wenigen Minuten geändert (`UpdateDataScan`). Vorher stand die Regel auf `< 1000000`. | `get_admin_activity` |
| Die früheren Scan-Läufe waren erfolgreich. | `get_datascan` |

**Wenn deine Diagnose abweicht** (`confidence` ist `mittel`, oder `category` ist
`Daten geändert`), lies `facts`:

- **Die Regeländerung steht in `facts`.** Das Modell hat sie gelesen und anders gewichtet. In
  `inferences` siehst du, an welcher Stelle seine Begründung von der erwarteten abweicht.
- **Die Regeländerung fehlt in `facts`.** Der Agent hat `get_admin_activity` für den Scan
  nicht aufgerufen. Die View `ops.v_tool_calls` zeigt, was er stattdessen gelesen hat.

In beiden Fällen änderst du nichts. Für solche Fälle hat die Zeile den `status` `offen`, und
ein Mensch liest sie.

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] Lies die Diagnose selbst und nicht nur die Zusammenfassung von Claude Code:
>   [BigQuery](https://console.cloud.google.com/bigquery) → `ops` → `v_incidents` →
>   **Abfragen**. Die Console schreibt `SELECT  FROM ... LIMIT 1000` und lässt die Spalten
>   leer. Setze ein `*` zwischen `SELECT` und `FROM` und klicke **Ausführen**. Eine View hat
>   keine Vorschau, und die Abfrage kostet bei dieser Grösse nichts.
> - [ ] Im Ergebnis steht eine Zeile, `category` ist `Regel zu streng`, `status` ist `offen`.
>   Der Schalter **JSON** über den Ergebnissen zeigt die Fakten untereinander, je eine Zeile
>   mit dem Tool in Klammern.
> - [ ] [Cloud Run → Jobs](https://console.cloud.google.com/run/jobs) → `triage` → die zweite
>   Execution → Logs: nach den `TOOL`-Zeilen der Bericht mit Kategorie, Fakten und
>   Schlussfolgerungen, am Ende die Tabelle der Tools mit Aufrufen und Zeichen, die Token und
>   die Dauer.
> - [ ] [BigQuery](https://console.cloud.google.com/bigquery) → `ops`: zwei Views neben der
>   Tabelle `incidents`.

**Einordnung**

An dieser Diagnose siehst du drei Regeln, die für jede Diagnose des Agenten gelten:

1. **`confidence` ist `hoch`, weil die Ursache ein Fakt ist.** Die Änderung der Regel steht
   im Audit-Log, mit Zeit und Konto. Der Agent musste sie nicht ableiten.
2. **Der Agent nennt das Konto.** Hier ist es deines, im Betrieb wäre es das des Kollegen.
   Bei dieser Person fragt man nach.
3. **Der Vorschlag stellt einen früheren Zustand wieder her.** Der Agent schlägt weder vor,
   die Daten anzupassen, noch die Regel zu löschen. So verlangt es die Instruction: Ein
   Vorschlag darf nur einen bekannten Zustand wiederherstellen oder einen idempotenten
   Schritt wiederholen.

---

## 6a. Vorfall 1 reparieren

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** Der Scan prüft wieder mit der ursprünglichen Schwelle.
> - **Du machst:** den Vorschlag des Agenten selbst umsetzen, mit einem Befehl und der Datei
>   aus dem Repo.

Du reparierst jetzt und nicht erst in Schritt 10. Sonst würde der nächste Lauf an zwei
Regeln scheitern, und der Agent hätte zwei Ursachen gleichzeitig vor sich.

**Prompt**

```text
Stelle den Scan trips-quality mit checks/trips_quality.yaml aus dem Repo wieder her, das ist
meine Kopie mit meiner Projekt-ID, und zeige mir danach die Schwelle der Regel
min-one-million-rows-per-version.
```

**Befehle**

```bash
gcloud dataplex datascans update data-quality trips-quality --location=europe-west6 \
  --data-quality-spec-file=checks/trips_quality.yaml

gcloud dataplex datascans describe trips-quality --location=europe-west6 --view=FULL \
  --format="value(dataQualitySpec.rules[4].sqlAssertion.sqlStatement)"
```

**Im Output von Claude Code**

- **Muss vorkommen:** das SQL der Regel mit `< 1000000`.

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] [BigQuery](https://console.cloud.google.com/bigquery) → `raw` → `trips` → Tab
>   **Data Quality** → Scan `trips-quality`: Die Regel zeigt wieder `< 1000000`.

---

## 6b. Vorfall 2 auslösen: der Code

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** Der zweite Vorfall läuft, während du in Schritt 7 die Tool Calls liest.
> - **Du machst:** einen Patch auf den Ingest-Job anwenden, den Job neu deployen, die
>   Pipeline starten.
> - **Wartezeit:** drei Minuten Build, danach scheitert die Pipeline nach sieben bis acht
>   Minuten. Du wartest nicht darauf.

**Ausgangslage**

Beim zweiten Vorfall ändert jemand den Code des Ingest-Jobs. Regeln und Rollen bleiben
gleich. Ein Kollege hat bemerkt, dass der Ingest bei einem zweiten Lauf derselben Version die
Partition ersetzt. Das kommt ihm riskant vor ("da könnte etwas verloren gehen"), und er
stellt auf Anhängen um. Der Patch liegt in `incidents/ingest-append.patch`, mit seiner
Begründung. Er ändert ein Wort: `WRITE_TRUNCATE` wird `WRITE_APPEND`.

Die Folge: Der nächste Lauf lädt die Version, die schon in `raw.trips` liegt, und hängt sie
an sich selbst an. Jede `trip_id` kommt dann doppelt vor, und die Regel
`trip-id-unique-per-version` aus Lektion 1 schliesst die Qualitätsschranke. Der Mart behält
die letzte gute Version.

> [!WARNING]
> **Ab hier geht absichtlich etwas kaputt.** Die Befehle stammen aus `incidents/README.md`,
> Abschnitt C. Claude Code führt sie nur aus, weil dein Prompt es ausdrücklich verlangt.

**Prompt**

```text
Lies incidents/README.md, Abschnitt C, und incidents/ingest-append.patch, und erkläre mir in
zwei Sätzen, was der Patch ändert und warum die Begründung im Patch trotzdem falsch ist.
Dann wende den Patch auf ingest/main.py an, deploye ingest-gtfs neu aus ingest/ wie in
Lektion 1 (ingest-sa, 2 GiB, 1 CPU, Task-Timeout 30 Minuten, keine Wiederholungen), und
starte gtfs-pipeline, ohne auf das Ende zu warten (gcloud workflows execute). Committe
nichts.
```

**Befehle**

```bash
git apply incidents/ingest-append.patch

gcloud run jobs deploy ingest-gtfs --source ingest --region europe-west6 \
  --service-account=ingest-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com \
  --memory=2Gi --cpu=1 --task-timeout=30m --max-retries=0

gcloud workflows execute gtfs-pipeline --location=europe-west6
```

**Im Output von Claude Code**

- **Muss vorkommen:** die Erklärung, warum die Begründung im Patch falsch ist. Sinngemäss:
  Das Ersetzen war Absicht. Eine Partition gehört zu genau einer Version, und ein zweiter
  Lauf derselben Version bringt dieselben Zeilen. Mit Ersetzen ist der zweite Lauf harmlos,
  mit Anhängen verdoppelt er die Daten.
- **Muss vorkommen:** ein Build für `ingest-gtfs` und die ID der neuen Execution.
- **Stopp, wenn:** Claude Code committen will, oder der Patch mehr als eine Zeile in
  `ingest/main.py` ändert.

**Selbst tippen**

Im zweiten Terminal, während der Build läuft. Claude Code führt diesen Befehl nicht aus, weil
du die Änderung selbst lesen sollst.

```bash
git diff ingest/main.py
```

Die Ausgabe zeigt genau eine geänderte Zeile: `WRITE_TRUNCATE` wird `WRITE_APPEND`. Direkt
darüber steht ein Kommentar, der das Ersetzen begründet. Der Patch lässt den Kommentar stehen
und ändert die Zeile darunter. Bleibt die Anzeige stehen, verlässt du sie mit `q`.

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] `git diff` hat im zweiten Terminal genau eine geänderte Zeile gezeigt.
> - [ ] [Cloud Build → Verlauf](https://console.cloud.google.com/cloud-build/builds): ein
>   neuer Build für `ingest-gtfs`, grün.
> - [ ] [Cloud Run → Jobs](https://console.cloud.google.com/run/jobs) → `ingest-gtfs` → Tab
>   Revisionen oder YAML: eine neue Generation, "Zuletzt geändert von" ist dein Konto.
> - [ ] [Workflows](https://console.cloud.google.com/workflows) → `gtfs-pipeline`: Eine
>   Execution ist `ACTIVE`.

**Einordnung**

Ein Kommentar, der dem Code darunter widerspricht, ist typisch für Änderungen, die in Eile
entstehen. Der Agent kann diesen Widerspruch nicht sehen, weil er kein Tool für das Repo hat.
Schritt 8 zeigt, wie weit er ohne den Code kommt.

Weiter mit Schritt 7. Er braucht die Pipeline nicht.

---

## 7. Tool Calls und Kosten

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** nachvollziehen, woher der Agent weiss, was er in Schritt 5 geschrieben hat, und
>   was die Diagnose gekostet hat.
> - **Du machst:** die Tool Calls der Diagnose aus Schritt 5 in ihrer Reihenfolge lesen.

In Schritt 5 hast du gelesen, was der Agent gefunden hat. Die Spalte `tool_calls` zeigt, wie
er dazu kam: welche Tools er aufgerufen hat, mit welchen Argumenten, und wie viel Text jedes
zurückgab. Diesen Nachweis braucht ein Team, bevor es einem Agenten vertraut. Es muss
nachprüfen können, worauf eine Diagnose beruht.

**Prompt**

```text
Zeige mir aus ops.v_incidents für den neuesten Vorfall: category, confidence,
tool_call_count, duration_seconds, prompt_tokens, output_tokens, model_version. Dann aus
ops.v_tool_calls die Aufrufe dieses Vorfalls in ihrer Reihenfolge: call_no, tool, args,
chars.
```

**Befehle**

```bash
bq query --use_legacy_sql=false \
  "SELECT category, confidence, tool_call_count, duration_seconds, prompt_tokens,
          output_tokens, model_version
   FROM ops.v_incidents ORDER BY created_at DESC LIMIT 1"

bq query --use_legacy_sql=false \
  "SELECT call_no, tool, args, chars FROM ops.v_tool_calls
   WHERE incident_id =
     (SELECT incident_id FROM ops.v_incidents ORDER BY created_at DESC LIMIT 1)
   ORDER BY call_no"
```

**Im Output von Claude Code**

- **Muss vorkommen:** sechs bis zehn Tool Calls. Der erste ist `get_workflow_execution`,
  weil die Instruction so beginnt.
- **Darf abweichen:** die Reihenfolge danach. Typisch ist dieser Weg:

| `call_no` | `tool` | Wozu |
|---|---|---|
| 1 | `get_workflow_execution` | So beginnt die Instruction. |
| 2 | `get_datascan` | Der Fehler kam aus `check_gate`. |
| 3 | `get_admin_activity` für den Scan | nach Änderungen der letzten Tage suchen |
| 4 | `execute_sql` auf `PARTITIONS` | die Zeilen pro Partition mit früheren Läufen vergleichen |
| 5 | `list_workflow_executions` | mit früheren Executions vergleichen, nicht in jedem Lauf |

Der Agent geht denselben Weg, den du in Lektion 2 in der Console von Hand gegangen wärst.

**Kosten im Testlauf**

| Grösse | Wert |
|---|---|
| Dauer | 80 bis 150 Sekunden |
| Prompt-Token | einige Zehntausend bis gut hunderttausend, über alle Aufrufe zusammen |
| Output-Token | ein paar Tausend |
| Kosten | fünf bis sieben Rappen |

Für den Preis eines Kaffees pro Monat könnte der Agent jeden Werktag einen Vorfall
untersuchen. Die zwanzig Minuten Suche von Hand aus der Einleitung kosten mehr.

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] [BigQuery](https://console.cloud.google.com/bigquery) → `ops` → `v_tool_calls` →
>   **Abfragen**, das `*` einsetzen wie in Schritt 5, **Ausführen**: eine Zeile pro Aufruf,
>   in der Reihenfolge des Agenten.
> - [ ] Lies in der Zeile zu `get_admin_activity` die Spalte `response_head`. Sie zeigt die
>   ersten 300 Zeichen der Antwort. Du siehst dort den Audit-Eintrag, aus dem der Fakt mit
>   deinem Konto stammt.
> - [ ] In `ops.v_incidents` steht eine Zeile mit `status` `offen`, und `tool_call_count`
>   liegt zwischen sechs und zehn.

**Einordnung**

`prompt_tokens` ist die Summe über alle Modellaufrufe. Jeder Aufruf schickt die Instruction
und alle bisherigen Antworten der Tools nochmals mit. Bei acht Aufrufen zählt die Instruction
achtmal, die erste Antwort siebenmal, die zweite sechsmal. Die Kosten wachsen darum ungefähr
quadratisch mit der Zahl der Aufrufe. Deshalb halten die Tools ihre Antworten knapp (Regel 2
in Schritt 3), und die Spalte `chars` zeigt, wie viel Text jedes Tool zurückgab.

---

## 8. Vorfall 2: die Diagnose

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** Der Agent findet eine Ursache, die in keinem Log steht.
> - **Du machst:** die gescheiterte Execution aus Schritt 6b untersuchen lassen und die
>   Diagnose mit der aus Schritt 5 vergleichen.
> - **Wartezeit:** Die Triage dauert drei bis acht Minuten.

Die Execution aus Schritt 6b ist inzwischen gescheitert, wieder in `check_gate`, diesmal an
der Regel `trip-id-unique-per-version`. Der Fehlertext unterscheidet sich von dem in Schritt
5 nur im Namen der Regel. Die Ursache ist eine andere. Der Agent kann den Code nicht lesen,
weil er kein Tool für das Repo hat. Er sieht, was sich anders verhält als früher, und muss
daraus ableiten, was geändert wurde.

**Prompt**

```text
Prüfe, dass die letzte Execution von gtfs-pipeline gescheitert ist und welche Regel sie
nennt. Starte dann triage mit ihrer ID und warte. Zeige mir aus ops.v_incidents die Zeile zu
dieser Execution: dieselben Spalten wie in Schritt 5, dazu tool_call_count und
duration_seconds.
```

**Befehle**

```bash
gcloud workflows executions list gtfs-pipeline --location=europe-west6 --limit=1

gcloud workflows executions describe EXECUTION-ID --workflow=gtfs-pipeline \
  --location=europe-west6

gcloud run jobs execute triage --region europe-west6 --wait --args=EXECUTION-ID

bq query --use_legacy_sql=false \
  "SELECT category, confidence, what_happened, cause, proposed_fix, facts, inferences,
          where_to_look, tool_call_count, duration_seconds
   FROM ops.v_incidents WHERE workflow_execution = 'EXECUTION-ID'"
```

**Während du wartest:** Die Triage dauert diesmal drei bis acht Minuten und braucht fünfzehn
bis zwanzig Tool Calls. Öffne [Cloud Run → Jobs](https://console.cloud.google.com/run/jobs)
→ `triage` → die dritte Execution → Logs und achte auf `TOOL get_load_jobs`. Danach kommen
nur noch ein oder zwei Aufrufe, dann der Bericht.

**Im Output von Claude Code**

- **Muss vorkommen:** der Zustand `FAILED` und die Regel `trip-id-unique-per-version`.
- **Darf abweichen:** Die Execution ist grün. Dann hat der Publisher seit deinem letzten Lauf
  eine neue Version veröffentlicht, und der erste Lauf mit Anhängen hat sie in eine leere
  Partition geschrieben. Starte den Workflow nochmals. Der zweite Lauf hängt die Version an
  sich selbst an und scheitert nach sieben bis acht Minuten.

**In der Diagnose des Agenten**

Was der Agent auf seinem Weg liest:

| Tool | Was er dort findet |
|---|---|
| `get_datascan` | Die Regel `trip-id-unique-per-version` ist gescheitert, es gibt Duplikate in einer Partition. |
| `execute_sql` auf `PARTITIONS` | Die neueste Partition hat doppelt so viele Zeilen, wie der Job geladen hat. Die anderen haben 2.6 Millionen. |
| `get_admin_activity` | ein Deploy von `ingest-gtfs` durch dein Konto, kurz vor dem Lauf |
| `list_builds` | ein Build für `ingest-gtfs` |
| `list_job_executions`, `get_execution_log` | Der Ingest-Job meldet 2.6 Millionen geladene Zeilen, wie immer. |
| `get_load_jobs` | Der letzte Load-Job schrieb mit `WRITE_APPEND`, alle früheren mit `WRITE_TRUNCATE`. |

Was in der Zeile stehen sollte:

| Spalte | Das sollte der Agent finden |
|---|---|
| `category` | `Code-Änderung` |
| `confidence` | `hoch` oder `mittel` |
| `facts` | die Funde aus der Tabelle oben: Duplikate, doppelte Zeilenzahl, der Deploy, `WRITE_APPEND` statt `WRITE_TRUNCATE` |
| `inferences` | Das neue Image hängt an, statt zu ersetzen. Darum liegt die Version doppelt in der Partition. |
| `proposed_fix` | den Ingest-Job aus dem bekannten Code neu deployen und den Workflow einmal laufen lassen, weil `WRITE_TRUNCATE` die Partition dann ersetzt. Kein Vorschlag, die Duplikate zu löschen. |

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] [BigQuery](https://console.cloud.google.com/bigquery) → `ops` → `v_incidents` →
>   **Abfragen**, das `*` einsetzen, **Ausführen**: zwei Zeilen. Die neue hat `category`
>   `Code-Änderung`.
> - [ ] In `proposed_fix` steht sinngemäss "neu deployen und einmal laufen lassen". Ein
>   `DELETE` kommt nicht vor.
> - [ ] Die Codeänderung steht in `inferences`. Der Deploy und `WRITE_APPEND` stehen in
>   `facts`.

**Einordnung**

```mermaid
flowchart TB
  subgraph V1["Vorfall 1: Die Ursache ist ein Fakt"]
    direction LR
    a1["Regel geändert auf &lt; 3000000<br/>get_admin_activity"]
    a2["Regel scheitert für alle Versionen<br/>get_datascan"]
    a3["Execution scheitert in check_gate<br/>get_workflow_execution"]
    a1 --> a2 --> a3
  end
  subgraph V2["Vorfall 2: Die Ursache ist eine Schlussfolgerung"]
    direction LR
    b1["Deploy von ingest-gtfs<br/>list_builds, get_admin_activity"]
    b2["Der Code hängt an statt zu ersetzen<br/>kein Tool, Schlussfolgerung"]:::schluss
    b3["Load-Job mit WRITE_APPEND<br/>get_load_jobs"]
    b4["Version liegt doppelt, Regel scheitert<br/>execute_sql, get_datascan"]
    b1 --> b2 --> b3 --> b4
  end
  V1 ~~~ V2
  classDef schluss stroke-dasharray: 6 4
```

Durchgezogener Rahmen: ein Fakt, mit einem Tool gelesen. Gestrichelter Rahmen: eine
Schlussfolgerung.

In Vorfall 1 hat der Agent die Ursache selbst gelesen. In Vorfall 2 hat er die Wirkung
gelesen (der Load-Job schreibt mit `WRITE_APPEND`) und den Zeitpunkt (ein Deploy kurz davor).
Die Codeänderung dazwischen hat er abgeleitet. Darum sind `hoch` und `mittel` beide
vertretbar. Wichtiger als der Wert ist, dass die Codeänderung in `inferences` steht und
nicht in `facts`. Diese Trennung verlangt das Schema, und ein Mensch kann sie nachprüfen.
Dem Agenten fehlt ein Tool für den Code. Übung 3 gibt es ihm.

<details>
<summary>Wie die Instruction aus einem Fehler des Agenten gewachsen ist</summary>

In einem Probelauf während der Entwicklung schlug der Agent an dieser Stelle auch vor, die
doppelten Zeilen zu bereinigen. Das wäre ein `DELETE` von Hand auf einer Rohdatentabelle
gewesen. Es ist unnötig, weil der nächste Lauf die Partition ersetzt, sobald der Code stimmt.
Seither steht in der Instruction: keine Bereinigung von Daten vorschlagen, solange nicht
belegt ist, dass der nächste Lauf sie nicht ersetzt. Auf diese Weise entsteht eine
Instruction. Jede Zeile geht auf einen beobachteten Fehler zurück, und sie steht im Repo, wo
jeder sie lesen kann.

</details>

---

## 9a. Der Workflow startet den Agenten

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** Der Workflow startet die Triage selbst, sobald er scheitert.
> - **Du machst:** die neue Workflow-Datei lesen, `workflow-sa` das Recht geben, `triage` zu
>   starten, und den Workflow unter demselben Namen neu deployen.

Bis jetzt hast du die Triage von Hand gestartet. `pipeline/workflow-gtfs-triage.yaml` ist
derselbe Workflow wie in Lektion 2. Die Schritte zwischen `init` und `done` sind unverändert
und stehen jetzt in einem `try`-Block. Der `except`-Zweig ist neu.

```mermaid
flowchart LR
  T["try: die Schritte aus Lektion 2<br/>run_ingest bis run_transform"]
  D["done<br/>Execution SUCCEEDED"]
  S["except: start_triage<br/>startet den Job triage<br/>mit der Execution-ID"]
  R["rethrow<br/>wirft denselben Fehler"]
  F["Execution FAILED<br/>Alarm und E-Mail<br/>wie in Lektion 2"]
  O["Job triage<br/>schreibt die Diagnose<br/>in ops.incidents"]
  T -- "kein Fehler" --> D
  T -. "ein Schritt scheitert" .-> S
  S --> R --> F
  S -. "wartet nicht" .-> O
```

Die Execution scheitert also wie bisher, und der Alarm aus Lektion 2 schickt wie bisher seine
E-Mail. Wenn sie ankommt, liegt die Diagnose schon in `ops.incidents`.

**Prompt 1: die Datei lesen**

```text
Lies pipeline/workflow-gtfs-triage.yaml und vergleiche mit pipeline/workflow.yaml. Erkläre
mir in je einem Satz, was im except-Zweig passiert, was der Job triage als Argument bekommt,
warum der Start der Triage einen eigenen try-Block hat, und warum der Fehler am Ende
weitergeworfen wird. Ändere nichts.
```

**Im Output von Claude Code**

| Frage | Das sollte Claude Code nennen |
|---|---|
| Was passiert im `except`-Zweig? | `start_triage` startet den Job `triage`, `rethrow` wirft den ursprünglichen Fehler weiter. |
| Was bekommt `triage` als Argument? | nur die Execution-ID. Keinen Fehlertext und keine Vermutung, damit der Agent selbst liest, was vorliegt. |
| Warum hat der Start einen eigenen `try`-Block? | Scheitert der Start der Triage, etwa weil eine Rolle fehlt, darf das den eigentlichen Fehler nicht verdecken. Dann steht eine Warnung im Log, und die E-Mail kommt trotzdem. |
| Warum wird der Fehler weitergeworfen? | Damit die Execution wie in Lektion 2 scheitert und der Alarm keinen Unterschied sieht. |

- **Stopp, wenn:** Claude Code eine Datei ändern will.

**Prompt 2: Rolle und Deploy**

```text
Gib workflow-sa auf dem Job triage die Rolle roles/run.jobsExecutorWithOverrides, nicht
Invoker: der Workflow startet triage mit einem Argument, und das ist ein Override. Deploye
pipeline/workflow-gtfs-triage.yaml als Workflow gtfs-pipeline in europe-west6, derselbe Name
wie bisher, mit workflow-sa und call-log-level log-all-calls. Starte ihn nicht.
```

**Befehle**

```bash
gcloud run jobs add-iam-policy-binding triage --region=europe-west6 \
  --member="serviceAccount:workflow-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com" \
  --role="roles/run.jobsExecutorWithOverrides"

gcloud workflows deploy gtfs-pipeline --source=pipeline/workflow-gtfs-triage.yaml \
  --location=europe-west6 \
  --service-account=workflow-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com \
  --call-log-level=log-all-calls
```

**Im Output von Claude Code**

- **Muss vorkommen:** die Rolle `roles/run.jobsExecutorWithOverrides` auf dem Job `triage`
  und ein Deploy unter dem Namen `gtfs-pipeline`.
- **Stopp, wenn:** Claude Code auf `triage` die Rolle `roles/run.invoker` vergibt, einen
  neuen Namen für den Workflow wählt oder den Workflow startet.

<details>
<summary>Warum reicht Invoker hier nicht?</summary>

Invoker erlaubt `run.jobs.run`: einen Job so starten, wie er deployt ist. Die Execution-ID
als Argument ist ein Override. Dafür gibt es eine eigene Berechtigung,
`run.jobs.runWithOverrides`, in der Rolle Cloud Run Jobs Executor with Overrides. Bekommt der
Workflow nur Invoker, steht im Log `Triage nicht gestartet` mit einem 403. Die E-Mail kommt
trotzdem, dafür sorgt der innere `try`-Block.

</details>

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] [Workflows](https://console.cloud.google.com/workflows) → `gtfs-pipeline` → Tab
>   Quelle: eine neue Revision. Im Diagramm steht rechts neben dem `try`-Block der
>   `except`-Zweig mit `start_triage` und `rethrow`.
> - [ ] Der Workflow heisst weiter `gtfs-pipeline`. Der Scheduler-Job aus Lektion 2 zeigt
>   darum unverändert auf ihn.

---

## 9b. Vorfall 3: die Rolle

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** Der Workflow scheitert, und die Diagnose entsteht, ohne dass du `triage`
>   startest.
> - **Du machst:** `workflow-sa` eine Rolle entziehen, zwei Minuten warten, die Pipeline
>   starten.
> - **Wartezeit:** zwei Minuten, bis der Entzug gilt. Danach rund drei Minuten bis zur
>   Diagnose und fünf Minuten bis zur E-Mail.

**Ausgangslage**

Jemand räumt in IAM auf und entfernt `workflow-sa` die Rolle Cloud Run Invoker auf
`ingest-gtfs`. Die Begründung: "Der Workflow braucht das doch nicht, der Job hat seinen
eigenen Account." Der nächste Lauf scheitert nach Sekunden mit 403, bevor irgendetwas geladen
wird.

> [!WARNING]
> **Ab hier geht absichtlich etwas kaputt.** Der Befehl stammt aus `incidents/README.md`,
> Abschnitt D. Claude Code führt ihn nur aus, weil dein Prompt es ausdrücklich verlangt.

**Prompt 1: die Rolle entfernen**

```text
Lies incidents/README.md, Abschnitt D. Entferne dann workflow-sa die Rolle Cloud Run Invoker
auf dem Job ingest-gtfs und sag mir die Uhrzeit. Starte gtfs-pipeline noch nicht.
```

**Befehle**

```bash
gcloud run jobs remove-iam-policy-binding ingest-gtfs --region=europe-west6 \
  --member="serviceAccount:workflow-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com" \
  --role="roles/run.invoker"
```

**Im Output von Claude Code**

- **Muss vorkommen:** ein Satz dazu, was kaputtgeht, und die Uhrzeit des Entzugs.
- **Stopp, wenn:** Claude Code den Workflow schon startet.

**Warte jetzt zwei Minuten.** So lange kann es dauern, bis der Entzug einer Rolle überall
gilt.

**Prompt 2: die Pipeline starten**

```text
Starte gtfs-pipeline und warte auf das Ende. Erwartung: Die Execution scheitert innert
Sekunden mit 403 beim Start von ingest-gtfs. Zeige mir den Fehlertext und dann die
Executions des Jobs triage.
```

**Befehle**

```bash
gcloud workflows run gtfs-pipeline --location=europe-west6

gcloud run jobs executions list --job=triage --region=europe-west6 --limit=3
```

**Im Output von Claude Code**

- **Muss vorkommen:** `PERMISSION_DENIED` beim Start von `ingest-gtfs`, und in der Liste der
  `triage`-Executions eine neue. Als gescheiterten Schritt nennt die Execution `rethrow` und
  nicht `run_ingest`, weil der Workflow den Fehler dort weitergeworfen hat. Die Meldung nennt
  den Job, und das Tool `get_workflow_execution` weist den Agenten auf diesen Fall hin.
- **Darf abweichen:** Die Execution wird grün. Dann galt der Entzug noch nicht. Warte, bis
  der Lauf nach rund sechs Minuten fertig ist, und starte den Workflow nochmals. Entferne
  die Rolle nicht ein zweites Mal, sie ist schon weg.

Was nach dem Start passiert:

| Wann | Was passiert | Wo du es siehst |
|---|---|---|
| nach Sekunden | Die Execution scheitert: `workflow-sa` darf `ingest-gtfs` nicht starten. | im Output von Claude Code |
| in derselben Sekunde | Der Workflow startet `triage`. "Ausgeführt von" ist `workflow-sa` und nicht dein Konto. | in der Liste der `triage`-Executions |
| nach rund 3 Minuten | Die dritte Zeile liegt in `ops.incidents`. | mit Prompt 3 |
| nach rund 5 Minuten | Die E-Mail `gtfs-pipeline fehlgeschlagen` kommt, Bedingung "Workflow fehlgeschlagen". | in deinem Postfach |

**Prompt 3: die Diagnose lesen** (nach drei Minuten)

```text
Zeige mir aus ops.v_incidents die neueste Zeile: created_local, category, confidence, cause,
proposed_fix, und die Fakten als Zeilen.
```

**Befehle**

```bash
bq query --use_legacy_sql=false \
  "SELECT created_local, category, confidence, cause, proposed_fix, facts
   FROM ops.v_incidents ORDER BY created_at DESC LIMIT 1"
```

**In der Diagnose des Agenten**

| Spalte | Das sollte der Agent finden |
|---|---|
| `category` | `Berechtigung` |
| `confidence` | `hoch` |
| `facts` | der 403 beim Start von `ingest-gtfs`, und der Eintrag `SetIamPolicy` auf `ingest-gtfs` von deinem Konto, mit dem entfernten Binding `roles/run.invoker serviceAccount:workflow-sa@...` |
| `proposed_fix` | das Binding wieder setzen, dann den Workflow einmal laufen lassen |

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] [Cloud Run → Jobs](https://console.cloud.google.com/run/jobs) → `triage`: Die neue
>   Execution zeigt "Ausgeführt von: workflow-sa".
> - [ ] [Workflows](https://console.cloud.google.com/workflows) → `gtfs-pipeline` → die rote
>   Execution → Logs: `run_ingest` scheitert, `start_triage` ruft `jobs.run` auf, `rethrow`
>   wirft den Fehler.
> - [ ] In `ops.v_incidents` steht eine dritte Zeile mit `category` `Berechtigung`. Du hast
>   `triage` dafür nicht gestartet.
> - [ ] [Monitoring → Alerting](https://console.cloud.google.com/monitoring/alerting): nach
>   fünf Minuten der Vorfall, und die E-Mail in deinem Postfach.

**Einordnung**

Die E-Mail ist jetzt die zweite Nachricht. Die Diagnose liegt schon vorher in der Tabelle. Im
Betrieb würde ein Webhook-Kanal die Zeile aus `ops.incidents` in die E-Mail oder in ein
Ticket schreiben. Das ist nicht Teil dieser Lektion.

---

## 10. Reparieren und schliessen

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** Die Pipeline läuft wieder grün, und du hast alle drei Vorfälle geschlossen.
> - **Du machst:** die Rolle wieder setzen, die Codeänderung zurücknehmen, neu deployen, einen
>   grünen Lauf abwarten, dann die drei Zeilen schliessen.
> - **Wartezeit:** rund drei Minuten Build und rund sechs Minuten Lauf.

Die Regel hast du in Schritt 6a zurückgestellt. Es bleiben die Rolle und der Code. Danach
läuft der Workflow einmal grün. Dieser Lauf ist der Beleg, und erst dann schliesst du die
drei Zeilen. Geschlossen bedeutet: behoben und durch einen Lauf bestätigt.

**Prompt 1: reparieren**

```text
Gib workflow-sa die Rolle Cloud Run Invoker auf dem Job ingest-gtfs wieder. Nimm dann die
Änderung in ingest/main.py mit git checkout zurück und zeige mir, dass git status sauber ist.
Deploye ingest-gtfs neu aus ingest/, mit denselben Einstellungen wie beim letzten Deploy
(ingest-sa, 2 GiB, 1 CPU, Task-Timeout 30 Minuten, keine Wiederholungen). Starte dann
gtfs-pipeline und warte auf das Ende, das dauert etwa sechs Minuten. Zeige mir das Ergebnis
und die Zeilen pro Partition von raw.trips.
```

**Befehle**

```bash
gcloud run jobs add-iam-policy-binding ingest-gtfs --region=europe-west6 \
  --member="serviceAccount:workflow-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com" \
  --role="roles/run.invoker"

git checkout ingest/main.py
git status

gcloud run jobs deploy ingest-gtfs --source ingest --region europe-west6 \
  --service-account=ingest-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com \
  --memory=2Gi --cpu=1 --task-timeout=30m --max-retries=0

gcloud workflows run gtfs-pipeline --location=europe-west6

bq query --use_legacy_sql=false \
  "SELECT partition_id, total_rows FROM raw.INFORMATION_SCHEMA.PARTITIONS
   WHERE table_name = 'trips' ORDER BY partition_id"
```

**Während du wartest:** Lies Schritt 11.

**Im Output von Claude Code**

- **Muss vorkommen:** ein `git status` ohne geänderte Dateien, die Execution mit
  `passed: true`, und bei den Partitionen hat die neueste wieder 2.6 Millionen Zeilen statt
  5.2.
- **Stopp, wenn:** Claude Code ein `DELETE` auf `raw.trips` vorschlägt. `WRITE_TRUNCATE`
  ersetzt die verdoppelte Partition beim Lauf, wie es der Agent in Schritt 8 geschrieben
  hat. Niemand muss eine Zeile löschen.

**Prompt 2: schliessen**

```text
Setze in ops.incidents alle Zeilen mit status offen auf status geschlossen, closed_by mein
Konto (SESSION_USER()), closed_at jetzt. Zeige mir danach aus ops.v_incidents alle Zeilen mit
created_local, category, status, closed_by.
```

**Befehle**

```bash
bq query --use_legacy_sql=false \
  "UPDATE ops.incidents
   SET status = 'geschlossen', closed_by = SESSION_USER(), closed_at = CURRENT_TIMESTAMP()
   WHERE status = 'offen'"

bq query --use_legacy_sql=false \
  "SELECT created_local, category, status, closed_by FROM ops.v_incidents"
```

**Im Output von Claude Code**

- **Muss vorkommen:** drei Zeilen, alle mit `status` `geschlossen` und deinem Konto in
  `closed_by`.
- **Stopp, wenn:** das `UPDATE` andere Spalten ändert als `status`, `closed_by` und
  `closed_at`.

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] [BigQuery](https://console.cloud.google.com/bigquery) → `ops` → `v_incidents` →
>   **Abfragen**, das `*` einsetzen, **Ausführen**: drei Zeilen, drei Kategorien, alle
>   `geschlossen`, mit deinem Konto in `closed_by`.
> - [ ] Ersetze das `*` durch `status, category, cause` und häng `WHERE status = 'offen'` an.
>   Die Liste ist leer. Diese Abfrage führt im Betrieb jemand jeden Morgen aus.
> - [ ] [Workflows](https://console.cloud.google.com/workflows) → `gtfs-pipeline`: Die
>   letzte Execution ist grün, der `except`-Zweig wurde nicht betreten.

**Einordnung**

Jeder der drei Vorschläge war ein Befehl, den der Agent selbst hätte ausführen können, und
alle drei Diagnosen waren richtig. Ob ein Agent selbst reparieren darf, entscheidet man
trotzdem pro Art von Massnahme und nicht pro Vorfall.

| Massnahme | Lässt sie sich umkehren? | Könnte ein Agent sie ausführen? |
|---|---|---|
| eine Rolle wieder setzen | ja, billig | ja, mit einer Rückfrage |
| einen Job aus bekanntem Code neu deployen | ja | ja, mit einer Rückfrage |
| Daten löschen | nein | nie |

Heute lautet die Antwort für alle drei Vorfälle nein. Man beginnt dort, wo ein Irrtum am
wenigsten kostet. Wer die Grenze später verschiebt, ändert zwei Stellen: `tools.py` und IAM.
Beide kann jeder lesen.

Das Schliessen unterscheidet die Tabelle vom Alarm aus Lektion 2:

| | Alarm in Monitoring (Lektion 2) | Zeile in `ops.incidents` |
|---|---|---|
| Wer schliesst | Monitoring, von selbst | du |
| Wann | nach fünf Minuten, sobald die Metrik wieder null zählt | wenn der Vorfall behoben und durch einen Lauf bestätigt ist |
| Was "geschlossen" bedeutet | Die Bedingung ist nicht mehr erfüllt. | Ein Mensch hat bestätigt, dass es behoben ist, und die Tabelle hält fest, wer. |

Monitoring ist der Rauchmelder, `ops.incidents` ist das Ticket, und der Agent schaut nach,
bevor du da bist.

---

## 11. Was jetzt läuft

`gtfs-pipeline` läuft wie bisher am Montag und am Donnerstag, `alerts-pipeline` jeden Tag.
Scheitert `gtfs-pipeline`, passiert jetzt Folgendes:

1. Der Workflow startet `triage` mit seiner Execution-ID.
2. Ein bis drei Minuten später liegt eine Zeile in `ops.incidents`: Kategorie, Fakten,
   Schlussfolgerungen, Vorschlag, Konfidenz und die Tool Calls, mit `status` `offen`.
3. Fünf Minuten nach dem Fehlschlag kommt die E-Mail.
4. Wer sie öffnet, liest zuerst `ops.v_incidents` mit `status = 'offen'`, dann die Console,
   und schliesst die Zeile, wenn der Vorfall behoben ist.

**Die drei Vorfälle im Vergleich**

| Vorfall | Scheitert nach | Diagnose nach | Tool Calls | Kosten |
|---|---|---|---|---|
| Regel zu streng | 6 bis 7 Minuten (Ingest, Scan) | plus 2 bis 3 Minuten | 6 bis 10 | 5 bis 7 Rappen |
| Code-Änderung | 7 bis 8 Minuten (Ingest, Scan) | plus 3 bis 8 Minuten | 15 bis 20 | 25 bis 30 Rappen |
| Berechtigung | Sekunden | plus 2 bis 3 Minuten | 5 bis 8 | 4 bis 6 Rappen |

Die Zahlen stammen aus zwei Projekten, deine eigenen stehen in `ops.incidents`. Die Spanne
bei der Diagnose kommt vom Modell: In einem Projekt brauchte es acht Sekunden pro Aufruf, im
anderen zwanzig, bei gleicher Instruction und gleichen Tools. Am teuersten ist der Vorfall,
bei dem die Ursache nirgends direkt steht und der Agent sie aus vier Stellen zusammensetzen
muss. An diesem Vorfall sucht auch ein Mensch am längsten.

**Wer entscheidet was**

| Entscheidung | Wer | Wo es steht |
|---|---|---|
| welches Tool als Nächstes, in welcher Reihenfolge | Modell | |
| was ein Fakt ist und was eine Schlussfolgerung | Modell | |
| welche der sechs Kategorien, welche Konfidenz, welcher Vorschlag | Modell | |
| welche Tools es gibt | Mensch | `tools.py` |
| was ein Tool zurückgibt und wie viel | Mensch | die Obergrenzen in `tools.py` |
| was der Agent schreiben darf: nichts | Mensch | `WriteMode.BLOCKED` und IAM |
| wann der Agent läuft | Mensch | der `except`-Zweig des Workflows |
| wie viele Modellaufrufe er hat: 30 | Mensch | `MAX_LLM_CALLS` |
| welche Werte eine Diagnose haben kann | Mensch | das Schema `Diagnose` |
| was ein Vorschlag sein darf | Mensch | die Instruction |
| ob etwas repariert wird | Mensch | Schritt 10 |

Das Modell liest und zieht Schlussfolgerungen. Alles andere steht in einer Datei oder in
IAM, und jemand kann es ändern und begründen.

**Was heute nicht vorkam**

- **Ein Agent mit Chat.** Unser Agent ist ein Job: Er läuft, wenn etwas scheitert, und endet.
  Für Agenten, die Anfragen beantworten, bietet Google eine eigene Laufzeit an, Vertex AI
  Agent Engine, mit `adk deploy`. Derselbe Code liefe dort als Dienst mit einer Adresse. Für
  eine Triage, die ein Workflow startet, ist ein Job einfacher, und er kostet nichts, solange
  nichts scheitert.
- **Mehrere Agenten,** die sich abstimmen.
- **Ein Agent, der repariert.** Technisch wäre das möglich. Wir haben uns dagegen
  entschieden, siehe Schritt 10.

---

## Übungen

In den Übungen schreibst du die Prompts selbst. Was dabei ausgeführt wird, verlangst du von
Claude Code. Selbst tippst du nur dort, wo **Selbst tippen** steht.

### Übung 1: ein vierter Vorfall, ohne Anleitung

Jemand löscht Daten. Ein `DELETE` entfernt aus der neuesten Partition von `raw.trips` so
viele Zeilen, dass weniger als eine Million bleiben. Es dürfen nicht null sein, denn eine
leere Partition zählt der Scan nicht.

Überlege, bevor du es tust:

1. Welche Regel wird scheitern?
2. Was kann der Agent finden?
3. Was ist die richtige Massnahme?
4. Warum die neueste Partition und keine ältere?

<details>
<summary>Antworten</summary>

1. Dieselbe Regel wie in Schritt 5, mit einer anderen Ursache.
2. Die Zeilen und `last_modified_time` pro Partition, und den `DELETE` in `JOBS_BY_PROJECT`,
   mit deinem Konto.
3. Den Workflow einmal laufen lassen. Der Ingest ersetzt die Partition, mehr braucht es
   nicht.
4. Eine ältere Partition käme nicht zurück, weil der Publisher nur die aktuelle Version
   liefert. Darum löscht ein Mensch, und der Agent hat kein Tool dafür.

</details>

**Selbst tippen**

Im zweiten Terminal. Löschen ist in diesem Kurs deine Aufgabe, wie in Lektion 2. Die
Bedingung nach `WHERE` schreibst du selbst, sie gehört zur Übung.

```bash
bq query --use_legacy_sql=false "DELETE FROM raw.trips WHERE ..."
```

Verlange danach von Claude Code, den Workflow zu starten und auf die Triage zu warten. Prüfe,
ob der Agent `Daten geändert` sagt und ob er nur den Lauf des Workflows vorschlägt. Lass die
Zeile schliessen wie in Schritt 10.

### Übung 2: dieselbe Execution zweimal

Starte `triage` ein zweites Mal mit der ID aus Schritt 8 und vergleiche die beiden Zeilen:
Kategorie, Fakten, Reihenfolge der Tools. Ein Modell antwortet auf dieselbe Frage nicht
zweimal gleich, das hast du in Lektion 3, Schritt 4 gesehen. Die Kategorie sollte gleich
sein, der Weg dorthin ist es nicht immer. Wer später eine Regel auf der Diagnose aufbaut,
stützt sie darum auf `category` und nicht auf den freien Text in `cause`.

### Übung 3: das fehlende Tool

In Schritt 8 hat der Agent die Wirkung der Codeänderung gelesen und den Zeitpunkt. Die
Änderung selbst konnte er nicht lesen, weil ihm ein Tool dafür fehlt. Fehlt einem Agenten ein
Fakt, hilft kein strengerer Prompt. Er braucht ein Tool.

Jeder Deploy aus dem Quellcode legt den Quellcode als ZIP im Bucket
`run-sources-PROJEKT-ID-europe-west6` ab, und `list_builds` nennt den Pfad.

**Die Aufgabe:** Schreibe ein Tool `get_source_diff(job_name)`.

- Es holt die Archive der letzten drei erfolgreichen Builds eines Jobs und entpackt sie.
- Es vergleicht je zwei aufeinanderfolgende als Unified Diff der Textdateien, mit den Zeiten
  der Builds.
- Es gibt zusammen höchstens hundert Zeilen zurück.
- Es nimmt drei Builds und nicht zwei, weil nach Schritt 10 der neueste Build die Reparatur
  ist. Das Modell kennt die Zeit der Execution und muss das Paar davor wählen. Schreib das in
  den Docstring.
- Die drei Regeln aus Schritt 3 gelten: nur die Jobs der Pipeline, knappe Antwort, kein
  Absturz.

**Selbst tippen**

Im zweiten Terminal. Das neue Tool braucht eine Rolle auf diesem Bucket. Claude Code gibt
`triage-sa` laut `CLAUDE.md` keine Rolle, die nicht in `agent/README.md` steht, darum
vergibst du sie selbst.

```bash
gcloud storage buckets add-iam-policy-binding \
  gs://run-sources-daeng-KÜRZEL-XXXX-europe-west6 \
  --member="serviceAccount:triage-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com" \
  --role="roles/storage.objectViewer"
```

**Einbauen**, mit eigenen Prompts in Claude Code:

1. das Tool in die Liste `ALL` eintragen
2. `triage` neu deployen
3. den Selbsttest starten (`--selftest`)
4. die Triage für die Execution aus Schritt 8 nochmals starten

**Vergleichen:** die zwei Zeilen zu dieser Execution in `ops.v_incidents`. Die Codeänderung
steht jetzt in `facts`, mit der Zeile aus dem Diff, und `confidence` ist `hoch`.

Eine Musterlösung liegt in `referenz/agent/get_source_diff.py`. Lies sie erst, wenn deine
Fassung läuft oder nicht laufen will.

---

## Wenn etwas schiefgeht

Wo unter "Was tun" ein Befehl oder eine Änderung steht, verlangst du sie von Claude Code mit
einem eigenen Prompt. Du tippst sie nicht.

| Schritt | Symptom | Ursache | Was tun |
|---|---|---|---|
| 1 | `datascans update` meldet einen Fehler zur Datei. | Deine Kopie von `checks/trips_quality.yaml` enthält noch `daeng-pect-olw5` statt deiner Projekt-ID, weil sie mit `git checkout` zurückgesetzt wurde. | Die ID ersetzen wie in Lektion 1, Schritt 8, dann `sed` nochmals. |
| 2 | `does not have the permission to access or use the endpoint` | Die Rolle für den Service-Account der Verbindung gilt noch nicht überall. | Zwei bis drei Minuten warten, dieselbe Abfrage nochmals. |
| 4 | Der Build scheitert mit einem Fehler bei `pip install`. | meist ein Netzproblem beim Build | Nochmals deployen. Bleibt der Fehler, das Build-Log in [Cloud Build](https://console.cloud.google.com/cloud-build/builds) ansehen und die Zeile mit dem Fehler im Chat nennen. |
| 4 | `SELFTEST ... ERROR ... 403` | `triage-sa` fehlt eine Rolle. Die Zeile nennt das Tool. | In der Tabelle in Schritt 4 die Rolle zum Tool suchen und setzen. Eine Minute warten, Selbsttest nochmals. |
| 4 | `SELFTEST` meldet `ERROR` bei allen Tools gleichzeitig. | Die Rollen sind gerade erst gesetzt und gelten noch nicht. | Eine Minute warten, dann nochmals. |
| 5, 8, 9b | Die Zeile hat `category` `unklar` und "Zeitbudget überschritten". | Das Modell war langsam. Der Job hat nach zehn Minuten abgebrochen und die Zeile mit dem geschrieben, was er bis dahin gelesen hatte. | Im Log der `triage`-Execution steht pro Modellaufruf eine Zeile `MODELL` mit der Dauer. Sind es Dutzende Sekunden pro Aufruf, drosselt Vertex AI das Projekt gerade, oder die Region ist langsam. Zehn Minuten warten, Triage nochmals starten. Die zweite Zeile ist dann die Diagnose, die erste bleibt als Beleg. |
| 5, 8, 9b | Die Triage endet ohne Bericht, im Log steht `max_llm_calls` oder `LlmCallsLimitExceeded`. | Der Agent hat 30 Modellaufrufe gebraucht, ohne fertig zu werden. Das ist selten. | Nochmals starten, der zweite Lauf geht meist einen kürzeren Weg. Kommt es wieder, im Log die `TOOL`-Zeilen ansehen: Welches Tool ruft er immer wieder auf? |
| 5, 8, 9b | Die Triage endet mit `ValidationError` für `Diagnose`. | Das Modell hat einen Wert ausserhalb des Schemas geliefert, meist eine Kategorie mit anderem Wortlaut. | Nochmals starten. Das Schema bleibt, wie es ist. Solche Werte abzuweisen ist seine Aufgabe. |
| 5, 8, 9b | Die Triage endet mit `429` oder `RESOURCE_EXHAUSTED` von Vertex AI. | zu viele Anfragen im Projekt in kurzer Zeit. Das kommt vor, wenn mehrere Triagen gleichzeitig laufen. | Eine Minute warten, nochmals starten. |
| 5, 8, 9b | Die Triage meldet `403` auf `aiplatform.googleapis.com`. | `triage-sa` fehlt Agent Platform User, oder `GOOGLE_CLOUD_LOCATION` steht nicht auf `eu`. | Beides prüfen, mit `gcloud run jobs describe triage` und in IAM. |
| 5 | `category` ist `Daten geändert`, oder `confidence` ist `mittel`. | Das Modell hat anders gewichtet oder ein Tool nicht aufgerufen. | Siehe Schritt 5, "Wenn deine Diagnose abweicht". `facts` lesen, nichts ändern. |
| 8 | Der Agent sagt `Konfigurationsfehler` oder `unklar`. | Er hat `get_load_jobs` nicht aufgerufen und den Schreibmodus nicht gesehen. Ohne ihn ist `unklar` eine ehrliche Antwort. | In `ops.v_tool_calls` prüfen, ob `get_load_jobs` vorkommt. Dann die Triage ein zweites Mal starten, wie in Übung 2. |
| 8 | Die Execution ist grün. | Der Publisher hat eine neue Version veröffentlicht. | Siehe Schritt 8. Den Workflow nochmals starten. |
| 9a | `gcloud workflows deploy` meldet einen Syntaxfehler. | Zeile und Spalte stehen in der Meldung. Meist ist es ein `: ` in einem Ausdruck ohne Anführungszeichen. | Die Datei im Repo ist geprüft. Mit `git diff` nachsehen, ob sie verändert wurde. |
| 9b | Die Execution ist grün statt rot. | Der Entzug der Rolle galt noch nicht. | Warten, bis der Lauf nach rund sechs Minuten fertig ist, dann nochmals starten. Die Rolle nicht nochmals entfernen, sie ist weg. |
| 9b | Die Execution ist rot, aber keine `triage`-Execution erscheint. | `workflow-sa` fehlt Cloud Run Jobs Executor with Overrides auf `triage` (Invoker reicht nicht), oder der Workflow läuft noch in der alten Revision. | Im Log der Workflow-Execution steht `Triage nicht gestartet` mit dem Grund, bei der Rolle `Permission 'run.jobs.runWithOverrides' denied`. [Workflows](https://console.cloud.google.com/workflows) → Tab Quelle zeigt die aktive Revision. |
| 9b | Die Triage läuft, aber `ops.incidents` bekommt keine Zeile. | Steht im Log der Bericht und danach ein Fehler bei `load_table`, fehlt Data Editor auf `ops`. Steht kein Bericht im Log, liegt es an der Triage selbst. | Das Log der `triage`-Execution lesen. Die Rolle setzen, oder bei den Zeilen zur Triage oben nachsehen. |
| 10 | `UPDATE` meldet `streaming buffer`. | Das sollte nicht vorkommen, denn der Job schreibt die Zeilen mit Load-Jobs und nicht per Streaming. Kommt es doch vor, hat jemand `write_row` geändert. | Mit `git diff agent/main.py` nachsehen. |
| 10 | Der Workflow scheitert wieder in `check_gate`, an der Regel `trip-id-unique-per-version`. | Der Ingest läuft noch mit dem alten Image. | `gcloud run jobs describe ingest-gtfs` zeigt die Generation. Der Build in Cloud Build muss grün und neuer sein. Dann nochmals starten. |
| alle | Claude Code sagt, ein Befehl sei gesperrt, und nennt den Auto-Modus. | Der Auto-Modus lässt diesen Befehl nicht zu. Ein Fehler liegt nicht vor. | Den Befehl lesen, mit der Liste vergleichen und mit der `!`-Zeile ausführen, die Claude Code anbietet. |
| 1, 6b, 9b | Claude Code weigert sich, einen Befehl aus `incidents/` auszuführen. | So verlangt es die Regel in `CLAUDE.md`. | Sag ihm, dass du es ausdrücklich verlangst, und lies, was es dir vorher sagt. |
| alle | Claude Code will etwas ausführen, das nicht in der Liste steht. | | Nicht freigeben. Frag im Chat, warum. |
