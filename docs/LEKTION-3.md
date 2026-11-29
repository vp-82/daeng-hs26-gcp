# Lektion 3: Ein Sprachmodell als Funktion in der Pipeline

> [!NOTE]
> **Am Ende dieser Lektion**
> - lädt der Cloud-Run-Job `ingest-alerts` die Bahnverkehrsinformationen der SBB nach
>   `raw.alerts`, eine Partition pro Tag.
> - liest Gemini den Text jeder ausgewählten Störungsmeldung genau einmal und füllt Spalten,
>   aufgerufen aus SQL mit `AI.GENERATE`.
> - steht in `marts.alert_decisions` für jede dieser Meldungen eine Stufe mit Begründung. Die
>   Stufe vergibt eine Regel in SQL.
> - startet der Workflow `alerts-pipeline` jeden Tag um 06:00.
> - kannst du sagen, was in dieser Pipeline das Sprachmodell liefert und was eine Regel, eine
>   Tabelle oder ein Test festlegt.

## Worum es geht

Nach Lektion 2 läuft die Pipeline: Der Fahrplan wird zweimal pro Woche geladen, geprüft und
transformiert, und ein Alarm meldet jeden Fehlschlag. Das Ergebnis sagt, wie viele Fahrten für
jede Buslinie der Verkehrsbetriebe Luzern (vbl) geplant sind. Es sagt nichts darüber, was im
Bahnverkehr um Luzern gerade gestört ist. Fällt eine Bahnlinie aus, suchen die Fahrgäste einen
Bus, und im Fahrplan steht davon nichts.

Diese Information gibt es nur als Text. Die SBB veröffentlichen ihre Bahnverkehrsinformationen
als offene Daten, zum Beispiel: "Interrupted train service on the Luzern - Arth-Goldau line
between Meggen and Immensee. This is due to exceptional construction work." Ein Mensch liest
daraus sofort den Ort, die Dauer und die Folge für die Busse. Eine Abfrage in SQL kann das
nicht.

Heute kommt ein Sprachmodell in die Pipeline, an genau einer Stelle. Es liest den Text einer
Meldung und füllt Spalten: Ursache, Auswirkung, Abschnitt, Beginn und Ende. Was aus diesen
Spalten folgt, entscheidet eine Regel in SQL, mit einer Mindestdauer, die ein Mensch begründen
kann. Der Merksatz der Lektion: Das Modell liest, die Regel entscheidet.

Neu in deinem Projekt sind am Ende:

- eine zweite Quelle mit einem zweiten Ingest-Job
- eine Verbindung von BigQuery zu Gemini, damit eine Abfrage das Sprachmodell aufrufen kann
- fünf dbt-Modelle und eine Seed-Tabelle, die du aus einer Spezifikation erzeugen lässt
- ein zweiter Workflow, der jeden Tag läuft

Nichts aus Lektion 1 und 2 wird geändert. Alles Neue kommt in neuen Dateien und neuen Tabellen
dazu.

## Der Fall

Die Verkehrsbetriebe Luzern betreiben die Busse in und um Luzern. Fällt in ihrem Gebiet ein Zug
aus, suchen die Fahrgäste an der Bus-Haltestelle neben dem Bahnhof eine andere Verbindung.
Jemand bei den vbl muss dann wissen, ob die Störung das eigene Gebiet betrifft und ob
Ersatzverkehr zu prüfen ist. Die Pipeline beantwortet das für jede Meldung der SBB mit einer
von drei Stufen und einem Satz Begründung.

![Drei Meldungen der SBB aus dem Oktober 2026 und ihre Stufe](img/lektion-3-fall-lage.svg)

Das Gebiet besteht hier aus neun Bahnhöfen, neben denen eine Bus-Haltestelle der vbl liegt. Sie
stehen in der Seed-Tabelle `vbl_bahnhoefe`, die ein Mensch pflegt (Schritt 5). Die Stufe steht
in der Spalte `decision`:

| Stufe | Wann | Was das für die vbl heisst | Oktober 2026 |
|---|---|---|---|
| `Ersatzverkehr prüfen` | Ein Bahnhof aus dem Gebiet liegt im gestörten Abschnitt, Züge fallen aus, und die Störung dauert mindestens 30 Minuten. | Im Gebiet fahren keine Züge. Jemand prüft, ob es Ersatzbusse braucht. | 4 Meldungen |
| `Planungshinweis` | Die Störung dauert mindestens 30 Minuten und liegt ausserhalb des Gebiets, auf einer Bahnlinie, die im Gebiet endet. Oder ein Bahnhof aus dem Gebiet liegt im Abschnitt, aber die Auswirkung ist weder Ausfall noch Ersatzverkehr. | Züge kommen in Luzern verspätet oder gar nicht an. Das ist ein Hinweis für die Planung. | 13 Meldungen |
| `keine` | Kein Bahnhof aus dem Gebiet ist Teil des Abschnitts oder Ende der Bahnlinie, oder die Störung dauert weniger als 30 Minuten. | Es ist nichts zu tun. | 2 Meldungen |

Im Oktober 2026 veröffentlichten die SBB 321 Meldungen. 19 davon sind Störungen, die einen
Bahnhof aus dem Gebiet nennen. Nur diese 19 liest das Sprachmodell.

Die zweite Grafik folgt einer dieser Meldungen vom Text bis zur Stufe:

![Von der Meldung Meggen - Immensee zur Entscheidung](img/lektion-3-fall-weg.svg)

Für eine Stufe braucht die Regel vier Angaben. Nur die erste kommt vom Sprachmodell:

| Was die Regel wissen muss | Am Beispiel Meggen - Immensee | Woher es kommt | Schritt |
|---|---|---|---|
| wo, was und wie lange | Ausfall zwischen Meggen und Immensee, 04:32 bis 07:30 | Das Sprachmodell liest es aus dem Text. | 4, 6 |
| welche Bus-Haltestelle zum Bahnhof gehört | Meggen gehört zu `Meggen, Kreuz` | Seed-Tabelle, von einem Menschen gepflegt | 5 |
| welche Buslinien dort halten | 24, 25, 27 und N3 | Fahrplan aus Lektion 1 und 2 | 6 |
| welche Stufe daraus folgt | Bahnhof im Abschnitt, 178 Minuten, Ausfall: `Ersatzverkehr prüfen` | Regel in SQL | 6, 8a |

Die Farben in `reason` zeigen, aus welcher Quelle jeder Teil der Begründung stammt.

## Die Karte

```mermaid
flowchart LR
  subgraph R["Repo: lesen, erzeugen"]
    A1["alerts/main.py<br/>lesen · Schritt 2"]
    A2["transform/SPEC-ALERTS.md → fünf dbt-Modelle<br/>erzeugt mit Claude Code · Schritt 6"]
    A3["seeds/vbl_bahnhoefe.csv<br/>Bahnhof → Bus-Haltestelle · Schritt 5"]
    A4["pipeline/workflow-alerts.yaml<br/>Schritt 9"]
  end
  subgraph G["Dein Projekt"]
    J["Cloud-Run-Job ingest-alerts<br/>ingest-sa · Schritt 3"]
    RA["raw.alerts<br/>eine Partition pro Tag"]
    C["Verbindung vertex-ai → Gemini<br/>Schritt 4"]
    T["Cloud-Run-Job transform-gtfs<br/>neu deployt · Schritt 7"]
    M["staging.stg_alerts<br/>intermediate.int_alerts_extracted<br/>marts.alert_decisions · Schritt 7, 8a, 8b"]
    W["Workflow alerts-pipeline<br/>Ingest → Transform · Schritt 9"]
    SC["Scheduler täglich 06:00<br/>Schritt 9"]
  end
  A1 --> J --> RA
  A2 --> T
  A3 --> T
  RA --> T
  C -. liest Text, füllt Spalten .-> M
  T --> M
  A4 --> W
  SC -. startet .-> W
  W -. startet .-> J
  W -. startet .-> T
```

## Bevor es losgeht

Voraussetzung ist der Stand nach Lektion 2: `transform/` enthält dein dbt-Projekt, der Job
`transform-gtfs` läuft, `marts.trips_per_route_day` existiert, und `workflow-sa`,
`scheduler-sa` und der Alarm sind eingerichtet. Welche Version des Fahrplans in `raw` liegt,
spielt heute keine Rolle. Die dbt-Modelle nehmen die neueste. Wer Lektion 1 und 2 nicht gemacht
hat, stellt den Stand mit [SCHNELLSTART.md](SCHNELLSTART.md) in einer Stunde her.

Die Befehle in diesem Abschnitt tippst du selbst. Claude Code startest du mit dem letzten.

Im Terminal, im Ordner `daeng-hs26-gcp`:

```bash
git pull
gcloud auth login
gcloud auth application-default login
gcloud config get-value project
claude
```

`gcloud config get-value project` zeigt dein Projekt. Wie in Lektion 2 nennen die Prompts
keine Projekt-ID. Erst wenn das richtige Projekt aktiv ist, startest du Claude Code.

Das Repo hat neue Dateien (`alerts/`, `transform/SPEC-ALERTS.md`,
`referenz/transform-alerts/`, `pipeline/workflow-alerts.yaml`) und neue Zeilen in `CLAUDE.md`.
Dein eigenes `transform/` bleibt vom `git pull` unberührt, weil die neuen Dateien anders
heissen als deine. Lief Claude Code schon vor dem `git pull`, startest du es neu, damit es die
neuen Regeln liest.

Öffne danach ein zweites Terminal im selben Ordner. Ab jetzt gibt es zwei Arten von
Befehlen, und jeder Codeblock sagt mit seinem Titel, zu welcher er gehört.

| Titel über dem Codeblock | Wer führt die Befehle aus | Wo | Was du tust |
|---|---|---|---|
| **Befehle** | Claude Code, nach deinem Prompt | im ersten Terminal, in Claude Code | Du tippst nichts. Du vergleichst, was Claude Code vorschlägt, mit der Liste und gibst frei. |
| **Selbst tippen** | du | im zweiten Terminal | Du tippst oder kopierst die Befehle. Claude Code führt sie nicht aus, und kein Prompt verlangt sie. |

Eine Ausnahme steht jeweils unter **Darf abweichen**: Sperrt der Auto-Modus einen Befehl aus
**Befehle**, führst du ihn in Claude Code mit der `!`-Zeile aus, die es anbietet. Auch das
geschieht im ersten Terminal.

Heute tippst du an zwei Stellen selbst:

| Schritt | Selbst tippen | Warum nicht Claude Code |
|---|---|---|
| 6 | `git status` | Du siehst selbst nach, welche Dateien Claude Code angelegt hat. |
| 7 | `cp -R` mit der Musterlösung, nur falls dein dbt-Projekt nicht baut | Claude Code liest `referenz/` laut `CLAUDE.md` nur, wenn du es ausdrücklich verlangst. |

### So ist jeder Schritt aufgebaut

| Block | Was er dir sagt |
|---|---|
| **In diesem Schritt** | das Ziel, was du tust, und ob du warten musst |
| **Prompt** | was du in Claude Code einfügst |
| **Befehle** | was Claude Code auf den Prompt hin ausführt. Die Liste ist zum Vergleichen da, du tippst sie nicht. |
| **Selbst tippen** | was du selbst im zweiten Terminal eintippst. Claude Code führt diese Befehle nicht aus. |
| **Im Output von Claude Code** | was vorkommen muss, was abweichen darf, und wann du stoppst |
| **Selbst prüfen** | was du mit eigenen Augen siehst, bevor du weitergehst |
| **Einordnung** | was der Schritt zeigt |

Du arbeitest wie bisher: Prompt einfügen, jeden Befehl lesen und mit der Liste vergleichen,
freigeben. Claude Code fasst am Ende zusammen, was es getan hat, und eine Zusammenfassung
kann falsch sein. Darum endet jeder Schritt mit **Selbst prüfen**.

Alle Zahlen der Lektion gelten für den Oktober 2026. Dieser Monat ist vorbei, darum sind sie
bei allen gleich.

---

## 1. Die zweite Quelle

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** die Quelle kennen, bevor ein Job sie lädt: eine Meldung der SBB mit ihren zwölf
>   Feldern.
> - **Du machst:** eine Meldung mit `curl` holen und ihre Zeitangaben vergleichen, an zwei
>   Tagen.

Der Fahrplan sagt, was fahren soll. Die Bahnverkehrsinformationen sagen, was gerade nicht
fährt. Die SBB veröffentlichen sie auf data.sbb.ch als offene Daten, ohne Schlüssel, und
aktualisieren sie alle fünf Minuten. Im Oktober 2026 waren es 321 Meldungen in 544 Zeilen,
weil jede Aktualisierung einer Meldung eine eigene Zeile ist. Aus derselben Quelle stammen die
Störungsmeldungen in der SBB-App.

An einer einzigen Meldung siehst du drei Eigenheiten, die später Arbeit machen:

| Eigenheit der Quelle | Woran du sie siehst | Folge für die Transformation |
|---|---|---|
| Der Text ist englisch. | `title`, `description` | Das Sprachmodell liest Englisch und liefert deutsche Kategorien (Schritt 4). |
| `startdatetime` und `enddatetime` enden auf `+00:00`, enthalten aber Schweizer Lokalzeit. | `startdatetime` steht auf 04:32, wie die erste Zeit im Text. | Sie rechnet mit der Zeitzone Europe/Zurich. |
| In `description` fehlen die Leerzeichen zwischen den Sätzen. | `07:30Interrupted train service` | Sie nimmt `description_html`. Dort steht an dieser Stelle `<br />`. |

**Prompt 1: eine Meldung vom 27. Oktober**

```text
Hole mit curl eine Meldung aus dem Dataset rail-traffic-information auf data.sbb.ch: der
Export-Endpunkt der Explore-API v2.1 als jsonl, mit dem Filter
where=startswith(published,'2026-10-27') und der Sortierung order_by=published, und zeige
mir die erste Zeile formatiert. Speichere nichts in einer Datei. Erkläre mir die Felder in
je einem halben Satz. Schau dir dann startdatetime, published und die erste Zeit im Text an
und sag mir, was dir auffällt.
```

**Befehle**

```bash
curl -sS -G "https://data.sbb.ch/api/explore/v2.1/catalog/datasets/rail-traffic-information/exports/jsonl" \
  --data-urlencode "where=startswith(published,'2026-10-27')" \
  --data-urlencode "order_by=published" | head -n 1
```

**Im Output von Claude Code**

- **Muss vorkommen:** eine Zeile JSON mit zwölf Feldern. `title` ist
  `Interrupted service: Meggen - Immensee`, `author` ist `SBB`, `cause` ist `null`.
- **Muss vorkommen:** die Beobachtung zu den Zeiten. `startdatetime` steht auf 04:32 und endet
  auf `+00:00`, die erste Zeit im Text ist ebenfalls 04:32, und `published` steht auf 03:34.
- **Darf abweichen:** Claude Code bietet am Ende an, weiter zu prüfen, jedes Mal mit einer
  anderen Frage. Geh nicht darauf ein und gib Prompt 2.
- **Stopp, wenn:** Claude Code die Antwort in eine Datei schreiben will.

Die zwölf Felder:

| Feld | Inhalt |
|---|---|
| `title`, `link` | Titel der Meldung und Verweis auf die Seite der SBB |
| `description`, `description_html` | der Text, einmal ohne und einmal mit HTML |
| `published` | Zeit der Veröffentlichung, echtes UTC |
| `startdatetime`, `enddatetime` | Beginn und Ende der Störung, Schweizer Lokalzeit mit dem Zusatz `+00:00` |
| `dailyvaliditybegin`, `dailyvalidityend` | tägliche Gültigkeit |
| `type` | `2` ist eine Störung, `5` die Entwarnung |
| `cause` | immer `null` |
| `author` | immer `SBB` |

Die Sortierung im Befehl sorgt dafür, dass alle dieselbe Zeile sehen, die früheste des Tages.
Ohne `order_by` liefert der Export die Zeilen in wechselnder Reihenfolge.

So sind die drei Zeiten zu lesen:

| Angabe | Wert am 27. Oktober | Was es ist |
|---|---|---|
| `startdatetime` | 04:32, mit `+00:00` | Schweizer Lokalzeit. Der Zusatz `+00:00` ist falsch. |
| erste Zeit im Text | 04:32 | Schweizer Lokalzeit |
| `published` | 03:34, mit `+00:00` | echtes UTC. In der Schweiz war es 04:34. |

Wörtlich gelesen wäre die Meldung eine Stunde vor der Störung erschienen. Richtig gelesen
erschien sie zwei Minuten nach dem Beginn.

**Prompt 2: ein zweiter Tag**

```text
Prüf das an einem zweiten Tag: Hol mit demselben Befehl die früheste Meldung vom
20. Oktober 2026 und vergleiche startdatetime, published und die erste Zeit im Text.
```

Der Befehl ist derselbe, mit `2026-10-20` im Filter.

**Im Output von Claude Code**

- **Muss vorkommen:** `title` ist `Interrupted service: Rüti ZH - Rapperswil SG`. `published`
  steht auf 02:43, `startdatetime` auf 04:40. Die beiden liegen rund zwei Stunden auseinander.

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] In der Ausgabe von Prompt 1 steht eine JSON-Zeile mit zwölf Feldern, und `title` nennt
>   Meggen - Immensee.
> - [ ] Suche in `description` die Stelle `07:30Interrupted`. Zwischen der Zeit und dem Satz
>   fehlt das Leerzeichen.
> - [ ] In der Ausgabe von Prompt 2 liegen `published` und `startdatetime` rund zwei Stunden
>   auseinander.

**Einordnung**

Bis zum 24. Oktober 2026 galt Sommerzeit. Darum beträgt der Abstand am 20. Oktober zwei Stunden
und am 27. Oktober eine. Eine feste Stunde abzuziehen wäre also falsch. Die Transformation
liest `startdatetime` ohne den Zusatz und hängt die Zeitzone Europe/Zurich an.

---

## 2. Den Job lesen

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** wissen, worin sich der zweite Ingest-Job vom ersten unterscheidet.
> - **Du machst:** `alerts/main.py` mit Claude Code lesen. Du änderst nichts.

Der Job liegt fertig im Repo, wie der erste in Lektion 1. Die beiden Quellen liefern
unterschiedlich: Der Fahrplan kommt alle paar Tage als ganze Version, die Meldungen kommen
laufend. Daraus folgen die Unterschiede, nach denen der Prompt fragt.

**Prompt**

```text
Lies alerts/main.py und alerts/SPEC.md. Erkläre mir die vier Schritte in je einem Satz.
Dann vergleiche mit ingest/main.py und nenne mir die drei wichtigsten Unterschiede: wie das
Fenster bestimmt wird, was eine Partition ist, und was bei einem zweiten Lauf desselben
Tages passiert. Ändere nichts.
```

**Im Output von Claude Code**

| Frage | Das sollte Claude Code nennen |
|---|---|
| die vier Schritte | das Fenster bestimmen, pro Tag die Meldungen holen, das Original im Bucket ablegen, nach BigQuery laden |
| wie das Fenster bestimmt wird | Ohne Angabe sind es heute und die zwei Tage davor. `FROM_DATE` und `TO_DATE` setzen ein anderes Fenster. |
| was eine Partition ist | ein Tag der Veröffentlichung. In `ingest/main.py` war es eine Version des Fahrplans. |
| was bei einem zweiten Lauf desselben Tages passiert | Der Job ersetzt die Partition dieses Tages. Es entstehen keine Duplikate. |

- **Stopp, wenn:** Claude Code eine Datei ändern will.

Die Gründe hinter dem Aufbau des Jobs:

| Entscheidung im Job | Grund |
|---|---|
| eine Anfrage pro Tag, mit `startswith` im Filter | `published` sieht aus wie ein Zeitstempel, ist beim Publisher aber ein Textfeld. "Alles seit gestern" lässt sich darum nicht abfragen, "alles von diesem Tag" schon. |
| drei Tage pro Lauf, mit Überlappung | Fällt ein Lauf aus, holt der nächste den Tag nach. |
| jede Partition wird ersetzt und nicht ergänzt | Die Überlappung erzeugt so keine Duplikate. Das Muster ist dasselbe wie bei den Versionen in Lektion 1, mit Tagen statt Versionen. |
| keine Deduplizierung | Eine Meldung, die der Publisher dreimal nachgeführt hat, liegt dreimal in `raw.alerts`. Die Rohschicht hält fest, was kam. Die Transformation räumt in Schritt 6 auf. |
| ein Tag ohne Meldungen schreibt nichts | Liefert der Publisher einen alten Tag später nicht mehr, bleiben Datei und Partition stehen, im Bucket und in BigQuery. |

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] Claude Code hat die Partition pro Tag, die Überlappung von drei Tagen und das Ersetzen
>   genannt.
> - [ ] Öffne `alerts/main.py` und suche `WRITE_TRUNCATE`. Der Kommentar sagt, dass ein zweiter
>   Lauf desselben Tages genau diese Partition ersetzt.

---

## 3. Deployen und laden

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** Der Oktober 2026 liegt in `raw.alerts`, 544 Zeilen in 30 Partitionen.
> - **Du machst:** `alerts/` als Cloud-Run-Job `ingest-alerts` deployen und den Job einmal für
>   den ganzen Oktober starten.
> - **Wartezeit:** der Build, wie in Lektion 1 zwei bis drei Minuten, und danach der Lauf über
>   31 Tage.

Der Job braucht keine neue Identität. `ingest-sa` darf in den Bucket schreiben und in `raw`
laden, und mehr braucht auch dieser Job nicht. Eine Identität gehört zu einer Aufgabe und
nicht zu einem Job.

Der erste Lauf lädt den ganzen Oktober 2026. Mit diesem Monat rechnet der Rest der Lektion.

| Start des Jobs | Fenster | Wann |
|---|---|---|
| mit `FROM_DATE` und `TO_DATE` | 1. bis 31. Oktober 2026 | einmal, in diesem Schritt |
| ohne Angabe | heute und die zwei Tage davor | jeden Tag, ab Schritt 9 |

Das Fenster gibst du nur dieser einen Execution mit. Der Job selbst bleibt unverändert.

**Prompt**

```text
Deploye alerts/ als Cloud-Run-Job ingest-alerts in europe-west6, gebaut aus dem Quellcode
mit dem Dockerfile, Service-Account ingest-sa, 512 MiB Speicher, 1 CPU, 10 Minuten Timeout,
ohne Wiederholung. Starte ihn danach einmal mit den Umgebungsvariablen FROM_DATE=2026-10-01
und TO_DATE=2026-10-31 nur für diese Execution, nicht als Änderung am Job, und warte auf das
Ende. Zeige mir die erste und die letzten fünf Zeilen des Logs.
```

**Befehle**

```bash
gcloud run jobs deploy ingest-alerts --source alerts --region europe-west6 \
  --service-account=ingest-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com \
  --memory=512Mi --cpu=1 --task-timeout=10m --max-retries=0

gcloud run jobs execute ingest-alerts --region europe-west6 --wait \
  --update-env-vars FROM_DATE=2026-10-01,TO_DATE=2026-10-31
```

**Im Output von Claude Code**

Im Log stehen nach dem Build diese Zeilen:

```text
Quelle https://data.sbb.ch/api/explore/v2.1/catalog/datasets/rail-traffic-information/exports/jsonl, Tage 2026-10-01 bis 2026-10-31
gs://daeng-KÜRZEL-XXXX-raw/raw/alerts/day=2026-10-01/alerts.jsonl  13 Zeilen
alerts$20261001  13 Zeilen
... ein Paar Zeilen pro Tag
Fertig: 31 Tage, 544 Zeilen in daeng-KÜRZEL-XXXX.raw.alerts
```

- **Muss vorkommen:** die letzte Zeile `Fertig: 31 Tage, 544 Zeilen`.
- **Muss vorkommen:** für den 31. Oktober eine Zeile mit
  `0 Zeilen, nichts abgelegt, nichts geladen`. An diesem Tag gab es keine Meldung.
- **Darf abweichen:** Der Auto-Modus sperrt den Deploy, wie in Lektion 2. Lies den Befehl,
  vergleiche ihn mit der Liste und führe ihn mit der `!`-Zeile aus, die Claude Code anbietet.
- **Stopp, wenn:** Claude Code die beiden Variablen mit `gcloud run jobs update` am Job selbst
  setzen will. Der Job würde dann jeden Tag den Oktober laden.

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] [Cloud Run → Jobs](https://console.cloud.google.com/run/jobs): zwei Jobs,
>   `ingest-gtfs` und `ingest-alerts`.
> - [ ] [Cloud Storage](https://console.cloud.google.com/storage/browser) →
>   `daeng-KÜRZEL-XXXX-raw` → `raw/alerts/`: 30 Ordner, einer pro Tag mit Meldungen, je eine
>   Datei. Der 31. Oktober fehlt, weil der Job für einen Tag ohne Meldungen nichts schreibt.
> - [ ] [BigQuery](https://console.cloud.google.com/bigquery) → `raw` → `alerts` → Details:
>   nach Tag partitioniert, 544 Zeilen, 30 Partitionen, alle Spalten STRING.

---

## 4. Das Sprachmodell einmal von Hand

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** das Sprachmodell einmal selbst aufrufen, aus SQL, auf eine einzige Meldung.
> - **Du machst:** eine Verbindung von BigQuery zu Gemini anlegen und `AI.GENERATE` zweimal
>   auf die Meldung aus Meggen anwenden.
> - **Wartezeit:** Die Rolle der Verbindung gilt nach zwei bis drei Minuten.

| Was der Schritt zeigt | Woran du es siehst |
|---|---|
| Das Sprachmodell ist eine Funktion. | `AI.GENERATE` nimmt Text und gibt Spalten zurück, mit den Typen aus dem `output_schema`. |
| Es rechnet in der EU. | Die Daten liegen in Zürich, und Gemini gibt es dort nicht. Der `endpoint` nennt darum `locations/eu`. |
| Zwei Aufrufe liefern nicht immer dasselbe. | `end` ist 07:30 oder 06:00. Darum liest die Pipeline jede Meldung nur einmal, siehe Schritt 6. |

BigQuery ruft Gemini nicht selbst auf. Es braucht dafür eine Verbindung. Das ist ein Objekt in
BigQuery mit einer eigenen Identität, einem Service-Account, den Google anlegt. Deine Abfrage
nennt nur die Verbindung. Damit sind zwei Identitäten beteiligt:

| Identität | Was sie tut | Rolle |
|---|---|---|
| Service-Account der Verbindung `vertex-ai` | ruft Gemini auf | Agent Platform User, in diesem Schritt |
| `transform-sa` | führt dbt aus und benutzt dabei die Verbindung | BigQuery Connection User, in Schritt 7 |

**Prompt 1: die Verbindung**

```text
Aktiviere die APIs bigqueryconnection und aiplatform. Lege in BigQuery eine Verbindung
vertex-ai vom Typ Cloud Resource in europe-west6 an. Zeige mir den Service-Account, den die
Verbindung bekommen hat, und gib ihm auf dem Projekt die Rolle Agent Platform User
(roles/aiplatform.user), sonst nichts. Sag mir, dass das Recht zwei bis drei Minuten
braucht, bis es gilt.
```

**Befehle**

```bash
gcloud services enable bigqueryconnection.googleapis.com aiplatform.googleapis.com

bq mk --connection --location=europe-west6 --connection_type=CLOUD_RESOURCE vertex-ai

bq show --connection daeng-KÜRZEL-XXXX.europe-west6.vertex-ai

gcloud projects add-iam-policy-binding daeng-KÜRZEL-XXXX \
  --member="serviceAccount:bqcx-PROJEKTNUMMER-xxxx@gcp-sa-bigquery-condel.iam.gserviceaccount.com" \
  --role="roles/aiplatform.user"
```

**Im Output von Claude Code**

- **Muss vorkommen:** der Service-Account der Verbindung. Du hast ihn nicht angelegt, Google
  hat das beim Anlegen der Verbindung getan. Er heisst
  `bqcx-PROJEKTNUMMER-xxxx@gcp-sa-bigquery-condel.iam.gserviceaccount.com`.
- **Muss vorkommen:** genau eine Rolle für diesen Service-Account, `roles/aiplatform.user`,
  und der Hinweis auf die zwei bis drei Minuten.
- **Darf abweichen:** Die beiden APIs sind oft schon aktiv. Dann ändert der erste Befehl
  nichts.
- **Stopp, wenn:** Claude Code eine weitere Rolle vergibt oder die Rolle einem anderen Konto
  gibt.

**Während du wartest:** Die Rolle gilt nach zwei bis drei Minuten. Öffne in dieser Zeit
[BigQuery](https://console.cloud.google.com/bigquery) → im Explorer dein Projekt aufklappen →
Verbindungen (englisch Connections) → `vertex-ai`. Dort stehen der Typ, die Region und der
Service-Account der Verbindung. In [IAM](https://console.cloud.google.com/iam-admin/iam) hat
dieser Service-Account die Rolle Agent Platform User.

**Prompt 2: der Aufruf**

```text
Nimm aus raw.alerts eine Störungsmeldung (type 2) aus dem Oktober 2026, deren Titel Meggen
enthält, die neueste Fassung. Rufe darauf AI.GENERATE auf: Verbindung vertex-ai, Endpunkt
die URL der EU-Multiregion für gemini-3.8-flash
(https://aiplatform.eu.rep.googleapis.com/v1/projects/PROJEKT/locations/eu/publishers/google/models/gemini-3.8-flash),
Temperatur 0, output_schema mit cause STRING (enum Bauarbeiten, technische Störung, Unfall,
Unwetter, Fremdeinwirkung, unbekannt), effect STRING (enum Ausfall, Verspätung, Umleitung,
Ersatzverkehr, Gleisänderung, Information), section_from STRING, section_to STRING, begin
STRING und end STRING (YYYY-MM-DD HH:MM:SS), severity INT64 (1 bis 3). Der Prompt sagt dem
Modell, dass es nur verwenden soll, was der Text sagt, Stationsnamen genau wie im Text, Zeiten
sind Schweizer Lokalzeit. Übergib title und description_html. Dry run zuerst. Zeige mir
Titel, die Spalten aus dem Schema und status. Dann führe genau dieselbe Abfrage ein zweites
Mal aus, ohne Ergebniscache (bq query --nouse_cache), und sag mir, ob sich etwas
unterscheidet.
```

Die Grafik zeigt, was die Abfrage mit der Meldung aus Meggen macht. Links steht die Meldung
als JSON, wie du sie aus Schritt 1 kennst. Rechts steht die Zeile, die `AI.GENERATE` daraus
macht. Gleiche Nummer und Farbe verbinden eine Stelle im Text mit ihrer Spalte.

![Was AI.GENERATE mit der Meldung aus Meggen macht](img/lektion-3-schritt-4.svg)

Von den zwölf Feldern gehen nur `title` und `description_html` an das Sprachmodell. Die
Spaltennamen, die Typen und die erlaubten Werte kommen aus dem `output_schema` und nicht aus
dem Text.

**Abfrage** (zum Vergleichen, im Kern)

```sql
SELECT
  m.title,
  g.cause, g.effect, g.section_from, g.section_to, g.begin, g.`end`, g.severity, g.status
FROM (
  SELECT title, description_html
  FROM raw.alerts
  WHERE _PARTITIONDATE BETWEEN '2026-10-01' AND '2026-10-31'
    AND type = '2' AND title LIKE '%Meggen%'
  ORDER BY published DESC LIMIT 1
) AS m,
UNNEST([AI.GENERATE(
  ('You extract structured facts from a Swiss railway disruption message. ',
   'Use only what the text says. Station names exactly as written. ',
   'Times are Swiss local time, return them as YYYY-MM-DD HH:MM:SS. ',
   'Title: ', m.title, '\nText: ', m.description_html),
  connection_id => 'daeng-KÜRZEL-XXXX.europe-west6.vertex-ai',
  endpoint => 'https://aiplatform.eu.rep.googleapis.com/v1/projects/daeng-KÜRZEL-XXXX/locations/eu/publishers/google/models/gemini-3.8-flash',
  model_params => JSON '{"generation_config": {"temperature": 0}}',
  output_schema => 'cause STRING NOT NULL OPTIONS(`enum` = [...]), effect STRING NOT NULL OPTIONS(`enum` = [...]), section_from STRING, section_to STRING, begin STRING, `end` STRING, severity INT64 NOT NULL'
)]) AS g
```

**Im Output von Claude Code**

| Spalte | Erwarteter Wert | Bemerkung |
|---|---|---|
| `cause` | `Bauarbeiten` | Der Text sagt "exceptional construction work". |
| `effect` | `Ausfall` | im zweiten Aufruf manchmal `Ersatzverkehr` |
| `section_from`, `section_to` | `Meggen`, `Immensee` | |
| `begin` | `2026-10-27 04:32:00` | |
| `end` | `2026-10-27 07:30:00` | manchmal `06:00:00`, die Zeit nach "lasts until approx." |
| `severity` | `3` | |
| `status` | leer | Der Aufruf ist gelungen. |

- **Muss vorkommen:** ein Dry run vor der Abfrage, danach eine Zeile mit diesen Spalten. Der
  Aufruf dauert etwa 15 Sekunden.
- **Darf abweichen:** Der zweite Aufruf liefert meist dasselbe wie der erste. Manchmal
  wechselt `end` zwischen 07:30 und 06:00 oder `effect` zwischen `Ausfall` und
  `Ersatzverkehr`.
- **Darf abweichen:** Schon der Dry run meldet
  `does not have the permission to access or use the endpoint`. Dann gilt die Rolle aus
  Prompt 1 noch nicht. Warte zwei bis drei Minuten und lass die Abfrage wiederholen.
- **Stopp, wenn:** Claude Code ein `CREATE MODEL` vorschlägt, ein anderes Sprachmodell als
  `gemini-3.8-flash` nimmt oder den zweiten Aufruf ohne `--nouse_cache` ausführt.

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] Im Ergebnis steht eine Zeile mit typisierten Spalten, und `status` ist leer.
> - [ ] Der zweite Aufruf lief mit `--nouse_cache` und brauchte wieder mehrere Sekunden.
> - [ ] Du hast `end` und `effect` aus beiden Aufrufen selbst verglichen.

**Einordnung**

Das Sprachmodell hat englischen Text gelesen und deutsche Kategorien geliefert, weil das
Schema sie vorgibt. Temperatur 0 bedeutet wenig Zufall und nicht keinen. Darum kann der zweite
Aufruf ein anderes Ende liefern als der erste.

<details>
<summary>Warum <code>--nouse_cache</code>?</summary>

Ohne diese Option beantwortet BigQuery die zweite, identische Abfrage aus seinem
Ergebniscache, in Millisekunden und mit demselben Ergebnis. Das Sprachmodell würde nicht
aufgerufen. Im Betrieb ist der Cache nützlich. Hier würde er die Schwankung verdecken, die du
sehen willst.

</details>

---

## 5. Die Brücke zum Fahrplan

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** wissen, woher die Seed-Tabelle `vbl_bahnhoefe` kommt und warum ein Mensch sie
>   pflegt.
> - **Du machst:** die neun Zeilen der Datei mit einer Abstandsabfrage auf `raw.stops`
>   vergleichen und die Datei nach `transform/seeds/` kopieren.

Die Meldung nennt den Bahnhof `Luzern`. Der Fahrplan der vbl kennt nur die Bus-Haltestelle
`Luzern, Bahnhof`. In GTFS sind das zwei Stationen, 64 Meter voneinander entfernt. Welcher
Bahnhof zu welcher Haltestelle gehört, ist Fachwissen. Es kommt nicht vom Sprachmodell. Es
steht in einer Tabelle, die ein Mensch pflegt.

Die Tabelle ist eine CSV-Datei im Repo, `vbl_bahnhoefe.csv`, mit neun Zeilen und den Spalten
`bahnhof` und `bushalt`. dbt nennt so etwas einen Seed: eine kleine Tabelle, die aus einer
Datei kommt und nicht aus einer Quelle. Sie ist versioniert wie Code. Wer einen Bahnhof
dazunimmt, ändert die Datei, und die Änderung hat einen Autor und ein Datum.

Entworfen wurde die Datei mit einer Abfrage: für jeden Bahnhof die Stationen im Umkreis von
200 Metern, aus den Koordinaten in `raw.stops`. Diese Abfrage stellst du jetzt nach, damit du
weisst, woher die neun Zeilen kommen.

**Prompt**

```text
Lies referenz/transform-alerts/seeds/vbl_bahnhoefe.csv, nur diese Datei. Zeige mir dann mit
einer Abfrage auf raw.stops (neueste Version, dry run zuerst) für jeden Bahnhof in der
Spalte bahnhof und zusätzlich für den Bahnhof "Rothenburg Station" die Stationen im Umkreis
von 200 Metern, mit Name und Distanz in Metern, über ST_DISTANCE auf stop_lat und stop_lon.
Nur Einträge mit location_type 1, das sind die Stationen, nicht die einzelnen Kanten.
Vergleiche das Ergebnis mit der Spalte bushalt und sag mir, wo die Datei etwas anderes
gewählt hat als den nächsten Nachbarn. Kopiere die Datei danach nach transform/seeds/.
```

So rechnet die Abfrage, am Bahnhof Luzern Verkehrshaus:

![Wie die Abfrage die nächste Station eines Bahnhofs findet](img/lektion-3-schritt-5.svg)

| Was die Abfrage tut | In BigQuery | Erklärung |
|---|---|---|
| den Bahnhof finden | `bahnhof = stop_name` | Die Datei enthält nur Namen. Die Koordinaten stehen in `raw.stops`. |
| nur Stationen nehmen | `location_type = '1'` | Die einzelnen Kanten einer Station fallen weg. |
| einen Punkt bilden | `ST_GEOGPOINT(lon, lat)` | Aus zwei Zahlen wird ein Punkt. |
| den Umkreis begrenzen | `ST_DWITHIN(a, b, 200)` | Es bleiben nur Paare im Umkreis von 200 Metern. |
| die Distanz messen | `ST_DISTANCE(a, b)` | Luftlinie zwischen zwei Punkten, in Metern |
| ordnen | `ROW_NUMBER()` | Rang pro Bahnhof. Rang 1 hat die nächste Station. |

Diese Funktionen sind in BigQuery eingebaut. Du musst nichts installieren.

**Im Output von Claude Code**

| Bahnhof | Nächste Station | In der Seed-Tabelle | Grund |
|---|---|---|---|
| Luzern | Luzern, Bahnhof, 64 m | Luzern, Bahnhof | die nächste Station. Dort halten die Busse. Luzern Bahnhofquai liegt 113 m entfernt. |
| Luzern Verkehrshaus | Luzern, Brüelstrasse, 155 m | Luzern, Verkehrshaus/Lido, 163 m | die Haltestelle, die zum Bahnhof gehört |
| Ebikon, Emmenbrücke | zwei und drei Stationen im Umkreis | Ebikon, Bahnhof und Emmenbrücke, Bahnhof | |
| Rothenburg Station | zwei Stationen, 102 m und 138 m | fehlt | An keiner der beiden hält eine Buslinie der vbl. Das hat die Autorin der Seed-Tabelle nachgesehen. |

- **Muss vorkommen:** ein Dry run vor der Abfrage, danach pro Bahnhof die Stationen im Umkreis
  mit Distanz.
- **Muss vorkommen:** der Hinweis, dass in der Seed-Tabelle bei Luzern Verkehrshaus nicht die
  nächste Station steht, und dass Rothenburg Station darin fehlt.
- **Darf abweichen:** Claude Code begrenzt den Umkreis mit `ST_DWITHIN` oder mit einer
  Bedingung auf `ST_DISTANCE`. Beides ist richtig.
- **Stopp, wenn:** Claude Code weitere Dateien aus `referenz/` liest oder den Inhalt der
  Datei ändert, statt sie zu kopieren.

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] `transform/seeds/vbl_bahnhoefe.csv` existiert, mit neun Zeilen und einer Kopfzeile.
> - [ ] In der Datei steht bei `Luzern Verkehrshaus` die Haltestelle
>   `Luzern, Verkehrshaus/Lido`. `Rothenburg Station` kommt nicht vor.

**Einordnung**

Die Abfrage schlägt vor, ein Mensch wählt aus. Hätte die Abfrage allein entschieden und immer
die nächste Station genommen, stünde bei Luzern Verkehrshaus die Brüelstrasse in der Tabelle,
und Rothenburg wäre dabei. Die Regel stünde dann im Code, und die Begründung stünde nirgends.

---

## 6. Die dbt-Modelle erzeugen

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** Der Aufruf aus Schritt 4 steht als dbt-Modell im Projekt, neben den dbt-Modellen
>   aus Lektion 2.
> - **Du machst:** Claude Code die Spezifikation `transform/SPEC-ALERTS.md` umsetzen lassen
>   und im erzeugten Code sechs Stellen prüfen, bevor du dein OK gibst.
> - **Wartezeit:** Claude Code braucht dafür einige Minuten.

Das Sprachmodell ist kein eigener Dienst mit eigener Oberfläche. Es ist ein Teil derselben
Transformation, gebaut vom selben Job und geprüft von denselben Tests. Die Transformation
hat wie in Lektion 2 drei Teile, je ein Dataset:

| Dataset | Aufgabe | Neue Tabellen |
|---|---|---|
| `staging` | räumt auf | `stg_alerts`: neueste Fassung, richtige Zeitzone, Text ohne HTML. `stg_stops`: die Haltestellen aus der Seed-Tabelle. `vbl_bahnhoefe`: die Seed-Tabelle. |
| `intermediate` | rechnet, was in den Daten nur indirekt steht | `int_alerts_extracted`: Hier liest das Sprachmodell. `int_routes_per_stop`: welche Buslinie wo hält. |
| `marts` | beantwortet die Frage | `alert_decisions`: eine Stufe pro Meldung, mit Begründung |

Neu sind sechs Tabellen. Drei dbt-Modelle aus Lektion 2 liefern zu.

```mermaid
flowchart LR
  subgraph Q["Quellen"]
    RA["raw.alerts"]
    RS["raw.stops"]
    RT["raw.stop_times"]
    CSV["vbl_bahnhoefe.csv"]
  end
  subgraph S["Staging: räumt auf"]
    SA["stg_alerts<br/>neueste Fassung, richtige<br/>Zeitzone, Text ohne HTML"]
    SEED["vbl_bahnhoefe<br/>Bahnhof und Haltestelle"]
    SS["stg_stops<br/>Haltestellen aus der Seed-Tabelle"]
  end
  subgraph I["Intermediate: rechnet"]
    IE["int_alerts_extracted<br/>Fakten aus dem Text,<br/>hier liest das Sprachmodell"]
    IR["int_routes_per_stop<br/>welche Buslinie hält wo"]
  end
  subgraph M["Mart: antwortet"]
    AD["alert_decisions<br/>eine Stufe pro Meldung,<br/>mit Begründung"]
  end
  L2A["aus Lektion 2:<br/>stg_trips, stg_routes"]
  L2B["aus Lektion 2:<br/>trips_per_route_day"]
  G(["Gemini über die<br/>Verbindung vertex-ai"])
  RA --> SA --> IE --> AD
  SA --> AD
  CSV --> SEED --> SS
  RS --> SS --> IR --> AD
  RT --> IR
  SEED --> IE
  SEED --> AD
  L2A --> IR
  L2B --> AD
  G -. liest Text, füllt Spalten .-> IE
  classDef tabelle fill:#f6f8fa,stroke:#8c959f,color:#1f2328
  classDef seed fill:#f6f8fa,stroke:#1a7f37,stroke-width:2px,color:#1f2328
  classDef lektion2 fill:#ffffff,stroke:#0969da,stroke-width:2px,color:#1f2328
  classDef modell fill:#ffffff,stroke:#8250df,stroke-width:2px,color:#8250df
  class RA,RS,RT,SA,SS,IE,IR,AD tabelle
  class CSV,SEED seed
  class L2A,L2B lektion2
  class G modell
  style Q fill:none,stroke:#8c959f
  style S fill:none,stroke:#8c959f
  style I fill:none,stroke:#8c959f
  style M fill:none,stroke:#8c959f
```

Drei Entscheidungen in diesen dbt-Modellen gehören zum Data Engineering und nicht zur KI. Sie
stehen in der Spezifikation. Die Nummern in der Grafik verweisen auf die Tabelle darunter.

![Von den Rohzeilen zur Stufe, und wer wo entscheidet](img/lektion-3-schritt-6.svg)

| Nr. | Entscheidung | Grund |
|---|---|---|
| 1 | **Vorauswahl.** Das Sprachmodell liest nur Störungen, die einen Bahnhof aus der Seed-Tabelle nennen. Das entscheidet eine Regel. | Alles andere kann das Gebiet der vbl nicht betreffen, und jeder Aufruf kostet Zeit und Geld. |
| 2 | **Einmal lesen.** Die Tabelle `int_alerts_extracted` ist inkrementell. Was darin steht, bleibt. | Zwei Aufrufe liefern nicht immer dasselbe, siehe Schritt 4. Würde jeder Lauf alles neu lesen, könnte sich eine Stufe ändern, ohne dass sich an der Störung etwas geändert hat. |
| 3 | **Regel in SQL.** Die Stufe vergibt ein `CASE`. Die Mindestdauer ist eine Variable. | Wer die Schwelle ändern will, ändert eine Zahl und begründet das. Einen Prompt ändert er dafür nicht. |

`transform/SPEC-ALERTS.md` beschreibt die dbt-Modelle, die Spalten und die Tests. Claude Code
ergänzt damit dein Projekt aus Lektion 2 und ändert keine seiner Dateien. Die Musterlösung
liegt in `referenz/transform-alerts/`.

**Prompt**

```text
Lies transform/SPEC-ALERTS.md und setze sie vollständig in transform/ um. Mein Projekt in
transform/ erfüllt transform/SPEC.md, ändere keine seiner Dateien. Schau den Ordner referenz/
nicht an, ausser für die Seed-Datei, die die Spezifikation nennt. Zeige mir am Ende die
Liste der neuen Dateien und die Modelle int_alerts_extracted und alert_decisions, und warte
auf mein OK.
```

**Im Output von Claude Code**

- **Muss vorkommen:** die Liste der neuen Dateien. Es sind zwölf:

| Ordner in `transform/` | Neue Dateien |
|---|---|
| `seeds/` | `vbl_bahnhoefe.csv` |
| `models/` | `sources_alerts.yml`, `schema_alerts.yml` |
| `models/staging/` | `stg_alerts.sql`, `stg_stops.sql` |
| `models/intermediate/` | `int_routes_per_stop.sql`, `int_alerts_extracted.sql` |
| `models/marts/` | `alert_decisions.sql` |
| `tests/` | `assert_extracted_end_after_begin.sql`, `assert_extracted_begin_matches_source.sql`, `assert_extracted_stations_exist.sql`, `assert_stg_stops_covers_seed.sql` |

- **Muss vorkommen:** der Code von `int_alerts_extracted` und `alert_decisions`. Danach wartet
  Claude Code auf dein OK. Gib es erst nach **Selbst prüfen**.
- **Darf abweichen:** Claude Code fragt unterwegs, ob es `dbt parse` ausführen oder die
  dbt-Dokumentation lesen darf. Beides darfst du erlauben, weil es dabei nur liest.
- **Darf abweichen:** Nach deinem OK bietet Claude Code vielleicht eine Auswahl an, wie es
  weitergehen soll. Wähle die Antwort, bei der es auf deinen nächsten Prompt wartet.
- **Stopp, wenn:** Claude Code eine Datei aus Lektion 2 ändern will oder weitere Dateien aus
  `referenz/` liest.
- **Stopp, wenn:** Claude Code `dbt build` auf deinem Rechner starten will. Das Sprachmodell
  würde die Meldungen dann schon lesen. Weil jede Meldung nur einmal gelesen wird, bliebe für
  den Job in Schritt 7 nichts übrig.
- **Stopp, wenn:** Claude Code gleich deployen will. Die Rolle und der Job kommen in Schritt
  7, mit eigenen Prompts.

**Selbst tippen**

Im zweiten Terminal, bevor du dein OK gibst. Claude Code führt diesen Befehl nicht aus, weil
du selbst nachsiehst, welche Dateien es angelegt hat.

```bash
git status
```

Die Ausgabe zeigt in `transform/` nur neue Dateien, wenn du dort nichts committet hast.

> [!IMPORTANT]
> **Selbst prüfen**
>
> Suche im Code diese sechs Stellen, bevor du dein OK gibst. SQL musst du dafür nicht
> schreiben können. Fehlt eine Stelle, sag es Claude Code.
> - [ ] `int_alerts_extracted.sql`: `AI.GENERATE` mit `output_schema`. Das Sprachmodell
>   liefert Spalten mit Typ.
> - [ ] `int_alerts_extracted.sql`: eine Adresse mit `locations/eu` und `gemini-3.8-flash`.
>   Das Sprachmodell rechnet in der EU.
> - [ ] `int_alerts_extracted.sql`: vor dem Aufruf ein Filter auf `message_type` und die
>   Seed-Tabelle. Das ist Entscheidung 1.
> - [ ] `int_alerts_extracted.sql`: `is_incremental`. Das ist Entscheidung 2.
> - [ ] `alert_decisions.sql`: ein `CASE` mit `Ersatzverkehr prüfen`, `Planungshinweis` und
>   `keine`. Das ist Entscheidung 3.
> - [ ] `alert_decisions.sql`: ein `var(...)` für die Mindestdauer. Die Schwelle ist eine
>   Zahl.
> - [ ] `git status` hat im zweiten Terminal in `transform/` nur neue Dateien gezeigt.

---

## 7. Als Job laufen lassen

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** Der Job `transform-gtfs` baut die neuen Tabellen, und das Sprachmodell liest die
>   19 Meldungen.
> - **Du machst:** `transform-sa` eine Rolle geben, den Job neu deployen und starten.
> - **Wartezeit:** der Build und der Lauf des Jobs. Auf das Sprachmodell entfällt davon rund
>   eine halbe Minute.

Es ist derselbe Job wie in Lektion 2. Du baust ihn neu, weil das dbt-Projekt gewachsen ist.
Neu ist eine einzige Rolle: `transform-sa` muss die Verbindung aus Schritt 4 benutzen dürfen.
Der Job ruft das Sprachmodell nicht selbst auf, das tut die Verbindung. Die Tabelle der zwei
Identitäten steht in Schritt 4.

**Prompt 1: die Rolle**

```text
transform-sa bekommt auf dem Projekt die Rolle BigQuery Connection User, sonst nichts.
Erkläre mir in einem Satz, warum der Job dieses Recht braucht, obwohl der Service-Account
der Verbindung schon Agent Platform User ist.
```

**Befehle**

```bash
gcloud projects add-iam-policy-binding daeng-KÜRZEL-XXXX \
  --member="serviceAccount:transform-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com" \
  --role="roles/bigquery.connectionUser"
```

**Im Output von Claude Code**

- **Muss vorkommen:** die Rolle `roles/bigquery.connectionUser` für `transform-sa` und ein
  Satz zur Begründung. Sinngemäss: Der Service-Account der Verbindung ruft das Sprachmodell
  auf. Der Job muss die Verbindung benutzen dürfen, und das ist eine eigene Berechtigung.
- **Stopp, wenn:** Claude Code `transform-sa` eine weitere Rolle gibt, zum Beispiel Agent
  Platform User. Diese Rolle gehört zum Service-Account der Verbindung.

**Prompt 2: Deploy und Lauf**

```text
Deploye transform/ nochmals als Cloud-Run-Job transform-gtfs, mit denselben Einstellungen
wie in Lektion 2 (europe-west6, aus dem Quellcode, transform-sa, 1 GiB, 1 CPU, 20 Minuten,
ohne Wiederholung, DBT_PROJECT auf meine Projekt-ID). Starte den Job und warte auf das Ende.
Zeige mir aus dem Log die Zeilen zu vbl_bahnhoefe, stg_alerts, int_alerts_extracted und
alert_decisions, alle Zeilen mit WARN, FAIL oder ERROR, und die Zusammenfassung.
```

**Befehle**

```bash
gcloud run jobs deploy transform-gtfs --source transform --region europe-west6 \
  --service-account=transform-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com \
  --memory=1Gi --cpu=1 --task-timeout=20m --max-retries=0 \
  --set-env-vars DBT_PROJECT=daeng-KÜRZEL-XXXX

gcloud run jobs execute transform-gtfs --region europe-west6 --wait
```

**Während du wartest:** Öffne [Cloud Run → Jobs](https://console.cloud.google.com/run/jobs)
→ `transform-gtfs` → die neue Execution → Logs. Zuerst läuft der Seed, dann laufen die
dbt-Modelle aus Lektion 2 wie bisher, dann die neuen. `int_alerts_extracted` wartet auf das
Sprachmodell, für die 19 Meldungen rund eine halbe Minute. BigQuery stellt die Aufrufe
parallel. Danach laufen die Tests.

**Im Output von Claude Code**

- **Muss vorkommen:** bei `int_alerts_extracted` der Eintrag `CREATE TABLE` mit `19.0 rows`,
  und am Ende die Zusammenfassung von dbt, im Testlauf
  `Done. PASS=55 WARN=0 ERROR=0 SKIP=0 NO-OP=0 REUSED=0 TOTAL=55`.
- **Darf abweichen:** die Zahl hinter `PASS`. Sie ist höher als in Lektion 2, weil dbt-Modelle
  und Tests dazugekommen sind, und sie hängt von deinem erzeugten Code ab.
- **Darf abweichen:** ein `WARN` bei `assert_extracted_stations_exist`. Das Sprachmodell hat
  dann einen Bahnhof anders geschrieben als der Fahrplan, und die Meldung bekommt keine
  Buslinien zugeordnet. Der Test meldet das, ohne die anderen Meldungen aufzuhalten. Lies die
  Zeile, mehr ist nicht zu tun.
- **Darf abweichen:** Der Auto-Modus sperrt den Deploy. Dann führst du den Befehl mit der
  `!`-Zeile aus, die Claude Code anbietet.
- **Stopp, wenn:** Claude Code nach einem Fehler von dbt von sich aus Dateien in `transform/`
  ändern will. Lies zuerst die Fehlermeldung und sieh in "Wenn etwas schiefgeht" nach.

<details>
<summary>Dein Projekt baut nicht, oder dbt endet mit einem Fehler, den du nicht in zwei
Minuten verstehst</summary>

Kopiere die Musterlösung in dein Projekt und deploye danach nochmals.

**Selbst tippen**

Im zweiten Terminal. Claude Code führt diesen Befehl nicht aus, weil es `referenz/` laut
`CLAUDE.md` nur liest, wenn du es ausdrücklich verlangst.

```bash
cp -R referenz/transform-alerts/models referenz/transform-alerts/seeds referenz/transform-alerts/tests transform/
```

Der Befehl gibt nichts aus. Er kopiert nur die drei Ordner und ersetzt darin die Dateien mit
denselben Namen. Dein Projekt aus Lektion 2 bleibt. Gib danach in Claude Code nochmals
Prompt 2.

</details>

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] [Cloud Run → Jobs](https://console.cloud.google.com/run/jobs) → `transform-gtfs`: Die
>   neue Execution ist grün. Im Log steht die Zusammenfassung von dbt ohne `ERROR` und ohne
>   `FAIL`.
> - [ ] [BigQuery](https://console.cloud.google.com/bigquery): `staging` hat `stg_alerts`,
>   `stg_stops` und `vbl_bahnhoefe` dazubekommen, `intermediate` hat `int_routes_per_stop`
>   und `int_alerts_extracted`, `marts` hat `alert_decisions`.
> - [ ] `int_alerts_extracted` → Vorschau: 19 Zeilen mit den Spalten aus dem Schema, dazu
>   `model_version` (`gemini-3.8-flash`) und die Token pro Zeile.

---

## 8a. Die Entscheidungen lesen

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** wissen, was die Regel entschieden hat und aus welcher Quelle jeder Teil einer
>   Entscheidung stammt.
> - **Du machst:** `marts.alert_decisions` lesen, zuerst alle Stufen, dann zwei Meldungen im
>   Einzelnen.

`marts.alert_decisions` ist die zweite Antwort im Projekt, nach `trips_per_route_day`. So
vergibt die Regel die Stufe, mit den Zahlen für den Oktober 2026:

```mermaid
flowchart TD
  A["19 Meldungen, die das Sprachmodell gelesen hat"] --> B{"Nennt die Meldung einen<br/>Bahnhof aus der Seed-Tabelle?"}
  B -- nein --> K1["keine<br/>2 Meldungen"]
  B -- ja --> C{"Dauert die Störung<br/>mindestens 30 Minuten?"}
  C -- nein --> K2["keine<br/>0 Meldungen"]
  C -- ja --> D{"Liegt der Bahnhof im Abschnitt, und ist<br/>die Auswirkung Ausfall oder Ersatzverkehr?"}
  D -- ja --> E["Ersatzverkehr prüfen<br/>4 Meldungen"]
  D -- nein --> P["Planungshinweis<br/>13 Meldungen"]
  classDef frage fill:#f6f8fa,stroke:#8c959f,color:#1f2328
  classDef ersatz fill:#ffffff,stroke:#bc4c00,stroke-width:2px,color:#bc4c00
  classDef hinweis fill:#ffffff,stroke:#0969da,stroke-width:2px,color:#0969da
  classDef keine fill:#ffffff,stroke:#8c959f,stroke-width:2px,color:#57606a
  class A,B,C,D frage
  class E ersatz
  class P hinweis
  class K1,K2 keine
```

Die erste Frage meint den Abschnitt und die Enden der Bahnlinie, also die Spalten
`section_from`, `section_to`, `line_from` und `line_to`.

**Prompt 1: alle Stufen**

```text
Zeige mir aus marts.alert_decisions die Anzahl Zeilen pro decision. Dann alle Zeilen mit
einer anderen Stufe als keine: title, location_kind, decision, reason, affected_trips,
sortiert nach decision und affected_trips absteigend. Dann die Zeilen mit Stufe keine,
title und reason.
```

**Im Output von Claude Code**

| `decision` | Zeilen | Was die Meldungen gemeinsam haben | Beispiele |
|---|---|---|---|
| `Ersatzverkehr prüfen` | 4 | Ein Bahnhof aus der Seed-Tabelle liegt im gestörten Abschnitt. | die vier in der Tabelle unten |
| `Planungshinweis` | 13 | Kein solcher Bahnhof liegt im Abschnitt, aber die Bahnlinie endet in Luzern. | Lenzburg - Beinwil am See, Sursee - Sempach-Neuenkirch, Wolhusen - Schüpfheim |
| `keine` | 2 | Der Text nennt Luzern nur im Hinweis auf eine Umleitung. Luzern ist weder Teil des Abschnitts noch Ende der Bahnlinie. | Aarau - Rupperswil, Aarburg-Oftringen - Rothrist |

- **Muss vorkommen:** 19 Zeilen insgesamt, 2 davon mit `keine`. In `reason` steht bei beiden
  sinngemäss "kein Bahnhof im Gebiet der Verkehrsbetriebe Luzern genannt".
- **Darf abweichen:** die Aufteilung der anderen 17 Zeilen. Im Testlauf waren es 4 und 13.
  Drei der vier Meldungen mit `Ersatzverkehr prüfen` melden "Limited train service" und
  "delays and cancellations". Sie bekommen diese Stufe nur, wenn das Sprachmodell als `effect`
  den Wert `Ausfall` gelesen hat. Mit `Verspätung` sind sie ein `Planungshinweis`.
- **Darf abweichen:** `affected_trips` bei Meggen - Immensee ist 15 oder 30. Das Sprachmodell
  hat als Ende 06:00 oder 07:30 gelesen, die Störung dauert dann 88 oder 178 Minuten. Die
  Stufe bleibt `Ersatzverkehr prüfen`.

Die vier Meldungen mit `Ersatzverkehr prüfen`:

| Meldung | Bahnhof im Abschnitt | Haltestelle aus der Seed-Tabelle | Buslinien |
|---|---|---|---|
| Meggen - Immensee | Meggen | Meggen, Kreuz | 4 |
| Emmenbrücke - Waldibrücke | Emmenbrücke | Emmenbrücke, Bahnhof | 2 |
| Luzern - Lenzburg | Luzern | Luzern, Bahnhof | 26 |
| Olten - Luzern | Luzern | Luzern, Bahnhof | 26 |

Auch "Emmenbrücke Gersag - Waldibrücke" ist ein `Planungshinweis`. Emmenbrücke Gersag steht
nicht in der Seed-Tabelle. Darum zählt nur das Ende der Bahnlinie in Luzern, mit allen 26
Buslinien am Bahnhof.

In `reason` steht die Begründung in einem Satz. Er fasst den Weg aus der zweiten Grafik in
"Der Fall" zusammen. Für Meggen - Immensee lautet er in der Musterlösung
`Ausfall im Abschnitt, 4 Linien an Meggen, Kreuz, 3.0 h, ca. 30 Fahrten`:

| Teil des Satzes | Quelle | Woher genau |
|---|---|---|
| `Ausfall` | Sprachmodell | Spalte `effect` |
| `im Abschnitt` | Sprachmodell und Seed-Tabelle | Der Abschnitt stammt aus dem Text. Dass Meggen zum Gebiet gehört, steht in der Seed-Tabelle. |
| `4 Linien an Meggen, Kreuz` | Seed-Tabelle und Fahrplan | Die Haltestelle steht in der Seed-Tabelle. Die Buslinien dort stammen aus `stop_times`. |
| `3.0 h` | Sprachmodell | Beginn und Ende aus dem Text |
| `ca. 30 Fahrten` | Mart aus Lektion 2 | Fahrten pro Tag dieser Buslinien, mal Dauer, durch 24 |

Der Wortlaut hängt von deinem erzeugten Code ab. Die Teile sind dieselben.

**Prompt 2: zwei Meldungen im Einzelnen**

```text
Zeige mir für die Meldungen "Interrupted service: Meggen - Immensee" und "Limited service:
Luzern - Lenzburg" aus marts.alert_decisions die Spalten begin_at, end_at, bus_stops und
routes, und aus intermediate.int_alerts_extracted die Spalten section_from, section_to,
line_from und line_to. Die beiden Tabellen gehören über alert_id zusammen.
```

**Im Output von Claude Code**

| | Meggen - Immensee | Luzern - Lenzburg |
|---|---|---|
| `begin_at` | 2026-10-27 03:32:00 | 2026-10-02 04:11:00 |
| `end_at` | 2026-10-27 06:30:00, vielleicht 05:00:00 | 2026-10-02 07:00:00 |
| `bus_stops` | Meggen, Kreuz | Luzern, Bahnhof |
| `routes` | 24, 25, 27, N3 | 26 Buslinien, von 1 bis N21 |
| `section_from` | Meggen | Luzern |
| `section_to` | Immensee | Lenzburg |
| `line_from` | Luzern | Emmenbrücke Gersag |
| `line_to` | Arth-Goldau | Waldibrücke |

- **Darf abweichen:** Claude Code zeigt die beiden Meldungen als Zeilen statt als Spalten.
  Die Werte sind dieselben.
- **Darf abweichen:** `end_at` bei Meggen. Der Wert hängt davon ab, welches Ende das
  Sprachmodell gelesen hat.

An diesem Ergebnis siehst du:

- **Die Zeiten stehen in UTC.** So zeigt BigQuery Zeitstempel an. 03:32 ist die Lokalzeit
  04:32 aus Schritt 4. Am 2. Oktober galt noch Sommerzeit, dort ist 04:11 die Lokalzeit 06:11.
- **In `routes` steht bei Meggen auch die Buslinie 27.** Sie hält in Meggen, hat aber im
  Zeitraum des Marts aus Lektion 2 keinen Verkehrstag. Darum zählt sie mit null Fahrten.
- **Bei "Luzern - Lenzburg" sind Abschnitt und Bahnlinie vertauscht.** Das Sprachmodell hat
  richtig gelesen. Schon der Text der SBB lautet "Limited train service on the Emmenbrücke
  Gersag - Waldibrücke line between Luzern and Lenzburg". Der Fehler liegt in der Quelle und
  wirkt bis in die Stufe:

| | So steht es im Text | Richtig herum |
|---|---|---|
| Bahnlinie | Emmenbrücke Gersag - Waldibrücke | Luzern - Lenzburg |
| Abschnitt | Luzern - Lenzburg | Emmenbrücke Gersag - Waldibrücke |
| Bahnhof aus der Seed-Tabelle im Abschnitt | Luzern | keiner |
| Stufe | `Ersatzverkehr prüfen` | `Planungshinweis` |

Kein Test fängt diesen Fehler ab, denn das Sprachmodell hat getan, was es soll. Denselben
Fehler hat die Meldung "Olten - Luzern". Ihr geht Übung 1 nach. Merk dir die beiden Meldungen.
In Lektion 4 geht es um solche Fälle.

Die Regel ist an zwei Stellen grob:

| Stelle | Was die Regel tut | Folge |
|---|---|---|
| Lage | Ein Abschnitt zählt, sobald ein Bahnhof aus der Seed-Tabelle eines seiner Enden ist. | Auch ein langer Abschnitt bekommt `Ersatzverkehr prüfen`, wenn die Störung weit vom Gebiet entfernt liegt. Darum heisst die Stufe "prüfen". |
| Fahrten | Sie rechnet Fahrten pro Tag mal Dauer durch 24. | Die Schätzung tut so, als führen nachts gleich viele Busse wie am Mittag. So steht es im Code. |

Für eine Stufe reicht das. Wer es genauer will, ändert die Regel und nicht das Sprachmodell.

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] [BigQuery](https://console.cloud.google.com/bigquery) → `marts` → `alert_decisions` →
>   Vorschau: 19 Zeilen. Lies `decision` und `reason` von drei Zeilen selbst.
> - [ ] In der Zeile "Interrupted service: Meggen - Immensee" ist `decision`
>   `Ersatzverkehr prüfen` und `bus_stops` ist `Meggen, Kreuz`.
> - [ ] 2 Zeilen haben die Stufe `keine`, 17 haben eine andere Stufe.

**Einordnung**

Die Stufe hängt an der Lage, der Auswirkung und der Dauer. An der Zahl der Fahrten hängt sie
nicht, denn die schwankt mit dem Ende, das das Sprachmodell gelesen hat. An einer Stelle wirkt
das Sprachmodell trotzdem auf die Stufe: Ob "Limited train service" ein `Ausfall` ist oder
eine `Verspätung`, liest es aus dem Text, und die Regel übernimmt diesen Wert.

---

## 8b. Der zweite Lauf

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** sehen, dass ein zweiter Lauf das Sprachmodell nicht mehr aufruft.
> - **Du machst:** `transform-gtfs` nochmals starten und `int_alerts_extracted` mit dem Stand
>   nach dem ersten Lauf vergleichen.
> - **Wartezeit:** der Lauf des Jobs.

**Prompt**

```text
Starte transform-gtfs nochmals und warte auf das Ende. Zeige mir danach aus
intermediate.int_alerts_extracted die Anzahl Zeilen, das kleinste und das grösste
extracted_at, und wie lange das Modell int_alerts_extracted diesmal laut dbt-Log gebraucht
hat.
```

**Im Output von Claude Code**

| | Erster Lauf in Schritt 7 | Zweiter Lauf |
|---|---|---|
| Zeilen in `int_alerts_extracted` | 19 | 19 |
| `extracted_at` | Zeit des ersten Laufs | unverändert |
| Aufrufe des Sprachmodells | 19 | 0 |
| dbt-Log bei `int_alerts_extracted` | `CREATE TABLE (19.0 rows)`, rund eine halbe Minute | `MERGE (0.0 rows)`, rund zwei Sekunden |

- **Muss vorkommen:** 19 Zeilen, das kleinste und das grösste `extracted_at` aus dem ersten
  Lauf, und im dbt-Log bei `int_alerts_extracted` der Eintrag `MERGE` mit `0.0 rows`.
- **Darf abweichen:** die Dauer in Sekunden.

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] `int_alerts_extracted` → Vorschau: `extracted_at` zeigt bei allen 19 Zeilen die Zeit
>   des ersten Laufs.
> - [ ] [BigQuery](https://console.cloud.google.com/bigquery) → `marts` → `alert_decisions` →
>   Tab **Lineage**: Rechts steht die Tabelle, links davon stehen ihre fünf direkten Quellen.
>   Mit dem Pfeil `<` an einem Kasten klappst du auf, woher er kommt. Hinter `stg_alerts`
>   erscheint `alerts` und dahinter dein Bucket, hinter `int_routes_per_stop` unter anderem
>   `stop_times`.
> - [ ] Vergleiche die Lineage mit dem Diagramm in Schritt 6. Es ist dasselbe Bild, nur
>   Gemini fehlt.

**Einordnung**

Im zweiten Lauf hat dbt das Sprachmodell nicht aufgerufen. Es ging kein Text in die EU, und es
entstanden keine Kosten. So wirkt Entscheidung 2 aus Schritt 6. In der Lineage fehlt Gemini,
weil der Modellaufruf für BigQuery eine Funktion in einer Abfrage ist, wie `COUNT`.

---

## 9. In den Workflow

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** Die Meldungen werden jeden Tag um 06:00 geladen und transformiert, ohne dass du
>   etwas startest.
> - **Du machst:** `workflow-sa` eine Rolle auf dem neuen Job geben, den Workflow
>   `alerts-pipeline` deployen und starten, einen Scheduler-Job anlegen.
> - **Wartezeit:** Der Lauf des Workflows dauert gut eine Minute.

Meldungen kommen jeden Tag, der Fahrplan kommt zweimal pro Woche. Darum bekommt die zweite
Quelle einen eigenen Workflow:

| | `gtfs-pipeline` aus Lektion 2 | `alerts-pipeline` |
|---|---|---|
| Quelle | Fahrplan | Meldungen |
| Takt | Montag und Donnerstag | täglich um 06:00 |
| Schritte | Ingest, Qualitätsschranke, Transform | Ingest, Transform |
| Prüfung der Daten | ein Scan zwischen Ingest und Transform | dbt-Tests im Transform-Job |
| Transform-Job | `transform-gtfs` | `transform-gtfs`, derselbe |
| Alarm | aus Lektion 2 | derselbe. Er gilt für alle Workflows und Jobs im Projekt. |

Beide Workflows enden mit Absicht im selben Transform-Job. dbt baut die Tabellen neu, und das
Sprachmodell liest dabei nur neue Meldungen.

**Prompt**

```text
workflow-sa bekommt Cloud Run Invoker auf dem Job ingest-alerts, sonst hat er schon alles.
Deploye pipeline/workflow-alerts.yaml als Workflow alerts-pipeline in europe-west6 mit
workflow-sa und call-log-level log-all-calls. Starte ihn einmal und warte auf das Ende.
Lege dann einen Scheduler-Job alerts-pipeline-schedule in europe-west6 an, täglich 06:00
Europe/Zurich, der über die Workflow-Executions-API eine Execution von alerts-pipeline
startet, OAuth mit scheduler-sa. Zeige mir das Ergebnis des Workflows und beide
Scheduler-Jobs.
```

**Befehle**

```bash
gcloud run jobs add-iam-policy-binding ingest-alerts --region=europe-west6 \
  --member="serviceAccount:workflow-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com" \
  --role="roles/run.invoker"

gcloud workflows deploy alerts-pipeline --location=europe-west6 \
  --source=pipeline/workflow-alerts.yaml \
  --service-account=workflow-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com \
  --call-log-level=log-all-calls

gcloud workflows run alerts-pipeline --location=europe-west6

gcloud scheduler jobs create http alerts-pipeline-schedule --location=europe-west6 \
  --schedule="0 6 * * *" --time-zone="Europe/Zurich" \
  --uri="https://workflowexecutions.googleapis.com/v1/projects/daeng-KÜRZEL-XXXX/locations/europe-west6/workflows/alerts-pipeline/executions" \
  --http-method=POST \
  --oauth-service-account-email="scheduler-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com"
```

**Im Output von Claude Code**

- **Muss vorkommen:** das Ergebnis des Workflows mit den Namen von zwei Executions,
  `ingest_execution` und `transform_execution`.
- **Muss vorkommen:** zwei Scheduler-Jobs, der aus Lektion 2 und `alerts-pipeline-schedule`
  mit `0 6 * * *` und `Europe/Zurich`.
- **Darf abweichen:** Im Log des Ingest steht `Fertig: 3 Tage`, mit einer Zeilenzahl, die vom
  heutigen Tag abhängt. Im dbt-Log steht bei `int_alerts_extracted` wieder `MERGE` mit
  `0.0 rows`, weil die neuen Tage nicht im Oktober liegen.
- **Stopp, wenn:** Claude Code `workflow-sa` die Rolle auf dem Projekt gibt statt auf dem Job
  `ingest-alerts`, oder eine zweite Rolle vergibt.

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] [Workflows](https://console.cloud.google.com/workflows): zwei Workflows,
>   `gtfs-pipeline` und `alerts-pipeline`. `alerts-pipeline` hat eine grüne Execution.
> - [ ] [Cloud Scheduler](https://console.cloud.google.com/cloudscheduler): zwei Jobs, einer
>   am Montag und Donnerstag, einer täglich.

---

## 10. Was jetzt läuft

Jeden Tag um 06:00 startet der Scheduler den Workflow `alerts-pipeline`:

1. `ingest-alerts` holt die Meldungen der letzten drei Tage und ersetzt ihre Partitionen.
2. `transform-gtfs` baut mit dbt alle Tabellen neu: Meldungen aufräumen, Haltestellen und
   Buslinien verbinden, neue Meldungen vom Sprachmodell lesen lassen, Fakten testen, Stufen
   vergeben.
3. Scheitert ein Schritt, kommt die E-Mail aus Lektion 2.

Zweimal pro Woche macht `gtfs-pipeline` dasselbe mit dem Fahrplan.

**Das Fenster von dbt steht auf dem Oktober**

| | Jeden Tag um 06:00 | Solange das Fenster von dbt auf dem Oktober steht |
|---|---|---|
| `raw.alerts` | Die letzten drei Tage werden ersetzt. | wächst jeden Tag |
| `stg_alerts` bis `alert_decisions` | dbt baut alles neu. | bleiben beim Oktober, 19 Zeilen |
| Sprachmodell | liest nur neue Meldungen in diesem Fenster | 0 Aufrufe |

Der Ingest lädt immer die letzten drei Tage. dbt rechnet auf einem eigenen Fenster, und das
wandert erst mit, sobald der Job dbt mit den Variablen `alerts_from` und `alerts_to` startet.
Hier bleibt es stehen, damit die Zahlen der Lektion für alle gleich sind.

**Wer entscheidet was**

| Entscheidung | Wer | Wo es steht |
|---|---|---|
| welche Ursache, welche Auswirkung, welcher Abschnitt und welche Zeiten im Text gemeint sind | Sprachmodell | |
| welche Meldungen das Sprachmodell liest | Regel | Filter auf `message_type` und die Seed-Tabelle in `int_alerts_extracted.sql` |
| welche Werte es liefern darf | Mensch | `output_schema` |
| ob seine Werte stimmen | Tests | `schema_alerts.yml` und `tests/` |
| welcher Bahnhof zu welcher Haltestelle gehört | Mensch | Seed-Tabelle `vbl_bahnhoefe` |
| ob eine Störung im Gebiet liegt oder nur eine Bahnlinie dorthin betrifft | Regel | `alert_decisions.sql` |
| ab welcher Dauer eine Störung eine Stufe bekommt | Mensch | Variable `min_duration_minutes` |
| ob das Sprachmodell eine Meldung ein zweites Mal liest: nein | Mensch | `is_incremental` in `int_alerts_extracted.sql` |

Das Sprachmodell liest, und das kann es besser als jede Regel. Alles andere steht in einer
Datei, die jemand ändern und begründen kann.

**Was es gekostet hat**

Die 19 Modellaufrufe für den Oktober haben zusammen knapp 17 000 Token verbraucht. Das kostet
ein paar Rappen. `int_alerts_extracted` führt die Token pro Zeile, damit kannst du nachrechnen.

**Was die Pipeline nicht tut**

Sie schreibt keinen Text für Fahrgäste und bestellt keinen Bus. Sie legt eine Zeile in eine
Tabelle, mit einer Stufe und einem Satz Begründung, und jemand bei den vbl liest sie. In
Lektion 4 kommt ein Agent dazu. Er liest nicht nur, er schaut selbst nach und macht einen
Vorschlag. Dort geht es auch darum, was er allein tun darf.

---

## Übungen

### Übung 1: die zweite vertauschte Meldung

In Schritt 8a hast du gesehen, dass bei "Luzern - Lenzburg" Abschnitt und Bahnlinie im Text
der SBB vertauscht sind. Eine zweite der vier Meldungen mit `Ersatzverkehr prüfen` hat
denselben Fehler.

1. Lass dir für die vier Meldungen `section_from`, `section_to`, `line_from` und `line_to` aus
   `intermediate.int_alerts_extracted` zeigen. Bei welcher Meldung ist der Abschnitt länger als
   die Bahnlinie?
2. Suche die Meldung vom 4. Oktober mit dem Titel "Limited service: Sursee - Rothenburg
   Station". Wie stehen Abschnitt und Bahnlinie dort?
3. Welche Stufe bekäme die vertauschte Meldung, wenn ihr Text richtig herum wäre?

<details>
<summary>Antworten</summary>

1. Bei "Olten - Luzern" vom 5. Oktober. Der Text lautet "on the Sursee - Rothenburg Station
   line between Olten and Luzern". Als Bahnlinie stehen Sursee und Rothenburg Station in der
   Tabelle, und der Abschnitt reicht von Olten bis Luzern.
2. Am Vortag meldeten die SBB denselben Abschnitt richtig herum: "on the Olten - Luzern line
   between Sursee and Rothenburg Station", mit derselben Ursache, einem gestörten
   Bahnübergang.
3. `Planungshinweis`. Im Abschnitt Sursee - Rothenburg Station liegt kein Bahnhof aus der
   Seed-Tabelle. Rothenburg Station fehlt dort mit Absicht, siehe Schritt 5. Richtig herum
   gelesen hätte der Oktober im Testlauf 2 Meldungen mit `Ersatzverkehr prüfen` und 15 mit
   `Planungshinweis`.

</details>

### Übung 2: die Stufe von Hand

Bestimme für drei Meldungen die Stufe von Hand, mit dem Diagramm aus Schritt 8a. Prüfe sie
danach in `marts.alert_decisions`.

| Meldung | Text der SBB, gekürzt |
|---|---|
| Hochdorf - Hitzkirch | "07.10.2026 21:10 - 08.10.2026 00:10 Interrupted train service on the Luzern - Lenzburg line between Hochdorf and Hitzkirch." |
| Reiden - Nebikon | "24.10.2026 15:36 - 16:30 Interrupted train service on the Olten - Luzern line between Reiden and Nebikon." |
| Emmenbrücke - Waldibrücke | "01.10.2026 13:02 - 16:00 Limited train service on the Luzern - Lenzburg line between Emmenbrücke and Waldibrücke. [...] Allow for delays and cancellations." |

1. Welche Stufe bekommt jede der drei Meldungen?
2. Welche Stufe bekäme "Reiden - Nebikon" mit einer Mindestdauer von 60 Minuten?
3. Bei "Emmenbrücke - Waldibrücke" hängt die Stufe an einer Spalte, die das Sprachmodell
   füllt. An welcher, und welche zwei Werte sind vertretbar?

<details>
<summary>Antworten</summary>

1. "Hochdorf - Hitzkirch" ist ein `Planungshinweis`: Kein Bahnhof aus der Seed-Tabelle liegt
   im Abschnitt, die Bahnlinie endet in Luzern, und die Störung dauert drei Stunden. "Reiden -
   Nebikon" ist aus demselben Grund ein `Planungshinweis`, mit 54 Minuten. "Emmenbrücke -
   Waldibrücke" hatte im Testlauf `Ersatzverkehr prüfen`: Emmenbrücke liegt im Abschnitt und
   steht in der Seed-Tabelle.
2. `keine`, denn 54 Minuten liegen unter 60. Dafür ändert man die Variable
   `min_duration_minutes` und keinen Prompt.
3. An `effect`. Der Text sagt "Limited train service" und "delays and cancellations". Mit
   `Ausfall` folgt `Ersatzverkehr prüfen`, mit `Verspätung` folgt `Planungshinweis`. Beide
   Werte sind vertretbar. Welchen das Sprachmodell bei dir gewählt hat, steht in
   `int_alerts_extracted`.

</details>

---

## Wenn etwas schiefgeht

| Schritt | Symptom | Ursache | Was tun |
|---|---|---|---|
| 1 | Die erste Zeile ist eine andere Meldung als Meggen - Immensee, oder data.sbb.ch lehnt `order_by` ab. | Die Sortierung wirkt nicht. | Den Filter enger setzen, dann gibt es genau eine Zeile: `where=startswith(published,'2026-10-27T03:34')`, ohne `order_by`. |
| 3 | `gcloud run jobs execute` kennt `--update-env-vars` nicht. | gcloud ist zu alt. | Tippe selbst im zweiten Terminal `gcloud components update` und gib den Prompt nochmals. Oder lass Claude Code den Job mit `gcloud run jobs update` auf das Fenster setzen, ausführen und die beiden Variablen danach mit `--remove-env-vars` wieder entfernen. Sonst lädt der Job jeden Tag den Oktober. |
| 3, 9 | Der Ingest endet mit HTTP 429 von data.sbb.ch. | mehr als 6000 Anfragen an einem Tag von derselben Adresse. Das passiert nur, wenn viele Leute hinter derselben Adresse sitzen oder ein Job in einer Schleife läuft. | Am nächsten Tag ist das Kontingent wieder da. |
| 3 | data.sbb.ch liefert für den Oktober weniger als 544 Zeilen. | Der Publisher liefert den Monat nicht mehr vollständig. | Die Dateien des Oktobers liegen im Repo. `referenz/alerts/2026-10/README.md` nennt den Befehl zum Laden. |
| 4 | `AI.GENERATE` meldet `does not have the permission to access or use the endpoint`. | Die Rolle für den Service-Account der Verbindung gilt noch nicht überall. Auch der Dry run meldet das. | Zwei bis drei Minuten warten, dann dieselbe Abfrage nochmals. Nichts ändern. |
| 4, 7 | `Publisher model ... locations/europe-west6 ... was not found` | Die Abfrage verwendet die regionale Adresse für Zürich. Gemini gibt es dort nicht. | Die Adresse der EU-Multiregion aus Schritt 4 verwenden. |
| 4 | Der zweite Aufruf ist in Millisekunden fertig und identisch. | Das war der Ergebniscache von BigQuery und nicht das Sprachmodell. | `bq query --nouse_cache` |
| 7 | dbt scheitert in `int_alerts_extracted` mit `LEFT SEMI JOIN cannot be used without a condition that is an equality`. | Die Vorauswahl steht als `EXISTS` mit einer Regex-Bedingung. Das erlaubt BigQuery nicht. | Alle Bahnhöfe mit `STRING_AGG` zu einem Muster verbinden und ein einziges `REGEXP_CONTAINS` verwenden. So steht es in der Spezifikation. |
| 7 | dbt scheitert mit `Failed to parse the option output_schema`. | meistens `enum` ohne Backticks. `ENUM` ist ein reserviertes Wort. | `` `enum` `` schreiben. |
| 7 | dbt scheitert in `int_alerts_extracted` mit `Access Denied` und `bigquery.connections.use`. | `transform-sa` fehlt die Rolle BigQuery Connection User. | Schritt 7, Prompt 1 |
| 7 | dbt meldet `Unsupported field type: TYPE_TIMESTAMP`. | Claude Code hat `begin` oder `end` im `output_schema` als TIMESTAMP angelegt. Das Schema erlaubt nur INT64, FLOAT64, BOOL, STRING, ARRAY und STRUCT. | STRING nehmen und danach parsen. So steht es in der Spezifikation. |
| 7 | Der Test `assert_stg_stops_covers_seed` schlägt fehl. | Eine Haltestelle in `vbl_bahnhoefe.csv` heisst im Fahrplan anders. | Mit einer Abfrage auf `raw.stops` den richtigen Namen suchen (`stop_name LIKE '%Emmenbrücke%'`), die Datei anpassen, den Job nochmals starten. |
| 7 | `WARN` bei `assert_extracted_stations_exist` | Das ist kein Fehler, siehe Schritt 7. | Die betroffene Meldung bekommt keine Buslinien und damit die Stufe `keine`. |
| 7 | Der Test `assert_extracted_begin_matches_source` schlägt fehl. | Das Sprachmodell hat eine andere Zeit im Text für den Beginn gehalten. Meistens ist der Text ungewöhnlich aufgebaut. | Die Zeile ansehen und mit dem Prompt aus Schritt 4 nachvollziehen. Der Test tut, was er soll. |
| 7 | Deine erzeugte Fassung baut nicht. | | Die Musterlösung mit dem Befehl unter **Selbst tippen** in Schritt 7 kopieren (nur die drei Ordner `models`, `seeds`, `tests`) und in Claude Code nochmals Prompt 2 geben. Hat deine Fassung Testdateien mit anderen Namen angelegt, lösch sie vorher. Sonst laufen die Tests doppelt. |
| 9 | Der Workflow scheitert in `run_ingest` mit `PERMISSION_DENIED`. | `workflow-sa` fehlt Cloud Run Invoker auf `ingest-alerts`. Die Rolle gilt pro Job. Oder sie ist gerade erst vergeben. | Lass Claude Code die Rolle setzen, oder warte eine Minute. Lass es dann den Workflow nochmals starten, mit `gcloud workflows run alerts-pipeline --location=europe-west6`. |
| alle | Claude Code sagt, ein Befehl sei gesperrt, und nennt den Auto-Modus. | Der Auto-Modus lässt diesen Befehl nicht zu. Ein Fehler liegt nicht vor. | Den Befehl lesen, mit der Liste vergleichen und mit der `!`-Zeile ausführen, die Claude Code anbietet. |
| alle | Claude Code will etwas ausführen, das nicht in der Liste steht. | | Nicht freigeben. Frag im Chat, warum. |
