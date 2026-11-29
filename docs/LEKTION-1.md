# Lektion 1: Daten rein, wiederholbar

> [!NOTE]
> **Am Ende dieser Lektion**
> - läuft in deinem Projekt der Cloud-Run-Job `ingest-gtfs`. Er holt den Schweizer Fahrplan vom
>   Publisher, legt ihn unverändert im Bucket ab und lädt ihn nach BigQuery.
> - liegen im Dataset `raw` acht Tabellen, jede mit einer Partition pro Version des Fahrplans.
> - startet Cloud Scheduler den Job am Montag und am Donnerstag um 11:00.
> - hast du dieselbe Version zweimal geladen und gesehen, dass die Zeilenzahlen gleich bleiben.
> - prüft der Scan `trips-quality` fünf Regeln auf `raw.trips`.

## Worum es geht

Eine Analyse beantwortet eine Frage einmal, auf einem Laptop. Ein Unternehmen braucht die
Antwort jede Woche neu. Niemand soll dafür etwas von Hand starten, und jemand muss sagen können,
ob die Antwort stimmt. Lektion 1 und 2 bauen dafür eine Pipeline auf Google Cloud.

Die Frage der beiden Lektionen lautet: Wie viele Fahrten fährt jede Linie pro Tag? Sie stammt
aus dem [Tutorial zur Datenanalyse](https://github.com/vp-82/daeng-hs26/blob/main/TUTORIAL.md).
Dort entsteht die Antwort auf dem Laptop, mit DuckDB und dbt. Das Tutorial ist keine
Voraussetzung. Wer es gemacht hat, erkennt die Schritte wieder.

Lektion 1 baut die erste Hälfte der Pipeline. Ein Job holt den Schweizer Fahrplan vom Publisher,
legt ihn unverändert ab und lädt ihn nach BigQuery. Er startet zweimal pro Woche von selbst, und
ein Scan prüft die Rohdaten. Lektion 2 macht aus den Rohdaten die Antwort. Code schreibst du
dabei keinen: Er liegt im Repo, und Claude Code führt die Befehle aus.

Was im Fahrplan steht, ist heute nebensächlich. Die Lektion zeigt, wie die Daten in dein Projekt
kommen und warum derselbe Lauf beliebig oft wiederholt werden darf.

## Die Karte

Jeder Kasten entsteht in einem Schritt dieser Lektion. Arbeitet Claude Code gerade, zeigt die
Karte, wo du stehst.

```mermaid
flowchart LR
  subgraph Q["Quelle"]
    P["opentransportdata.swiss<br/>GTFS-Zip, Mo und Do<br/>Schritt 1"]
  end
  subgraph R["Repo: lesen, ändern"]
    S["ingest/SPEC.md, ingest/main.py<br/>lesen · Schritt 2"]
    Y["checks/trips_quality.yaml<br/>Projekt-ID einsetzen · Schritt 8"]
  end
  subgraph G["Dein Projekt"]
    SA["Service-Account ingest-sa<br/>Schritt 3"]
    B["Cloud Build, Artifact Registry<br/>Image · Schritt 4"]
    J["Cloud-Run-Job ingest-gtfs<br/>deployt · Schritt 4"]
    BK["Bucket raw/gtfs/version=...<br/>Schritt 5"]
    BQ["BigQuery raw, 8 Tabellen<br/>eine Partition pro Version · Schritt 5, 7b"]
    SC["Cloud Scheduler Mo und Do 11:00<br/>scheduler-sa · Schritt 7a"]
    DQ["Dataplex-Scan trips-quality<br/>Ergebnis in checks · Schritt 8"]
  end
  S --> B --> J
  SA -. läuft als .-> J
  P --> J
  J --> BK --> BQ
  SC -. startet .-> J
  Y --> DQ
  DQ -. prüft .-> BQ
```

## Bevor es losgeht

Voraussetzung ist [VORBEREITUNG.md](VORBEREITUNG.md): gcloud und Claude Code sind installiert,
dein Projekt `daeng-KÜRZEL-XXXX` existiert, und der Bucket `daeng-KÜRZEL-XXXX-raw` ist angelegt.

Die Befehle in diesem Abschnitt tippst du selbst. Claude Code startest du mit dem letzten.

Im Terminal, im Ordner `daeng-hs26-gcp`:

```bash
git pull
gcloud auth login
gcloud auth application-default login
claude
```

Bei beiden Anmeldungen öffnet sich der Browser, und beide Male wählst du das ZHAW-Konto. Die
Anmeldung von gcloud läuft bei ZHAW-Konten nach einigen Stunden ab. Mit einer frischen Anmeldung
unterbricht dich das nicht mitten in der Lektion.

Das Repo hat sich seit der Vorbereitung geändert. Lief Claude Code schon vor dem `git pull`,
startest du es neu, damit es die neue `.claude/settings.json` liest.

Dein Projekt findest du in der Console über die Projektauswahl oben links, im Tab **Alle**,
unterhalb der Organisation `zhaw.ch`. In "Zuletzt verwendet" steht es erst, wenn du es einmal
geöffnet hast. Die Links zur Console in dieser Anleitung öffnen das zuletzt gewählte Projekt.
Prüfe oben links, dass es deines ist.

### So ist jeder Schritt aufgebaut

Jeder Schritt hat dieselben Blöcke, in derselben Reihenfolge. Das gilt für alle Lektionen.

| Block | Was er dir sagt |
|---|---|
| **In diesem Schritt** | das Ziel, was du tust, und ob du warten musst |
| **Prompt** | was du in Claude Code einfügst |
| **Befehle** | was Claude Code auf den Prompt hin ausführt. Die Liste ist zum Vergleichen da, du tippst sie nicht. |
| **Selbst tippen** | was du selbst in einem zweiten Terminal eintippst. Claude Code führt diese Befehle nicht aus. |
| **Während du wartest** | was du dir in der Console ansiehst, solange ein Befehl läuft |
| **Im Output von Claude Code** | was vorkommen muss, was abweichen darf, und wann du stoppst |
| **Selbst prüfen** | was du mit eigenen Augen siehst, bevor du weitergehst |
| **Einordnung** | was der Schritt zeigt |

In dieser Lektion steht über jedem Codeblock eines Schritts **Befehle**. Du tippst heute nur die
vier Befehle oben selbst. **Selbst tippen** kommt erst in späteren Lektionen vor, ebenso
**Ausgangslage** und eine Warnung, wenn ein Schritt absichtlich etwas kaputt macht.

So gehst du in jedem Schritt vor:

1. Füge den Prompt in Claude Code ein.
2. Lies mit. Claude Code sagt vor jedem Befehl in einem Satz, wozu er dient.
3. Vergleiche jeden Befehl, der etwas anlegt oder ändert, mit der Liste unter **Befehle**. Die
   Platzhalter `daeng-KÜRZEL-XXXX` und `PROJEKTNUMMER` stehen für deine Werte.
4. Lies **Im Output von Claude Code** und geh die Liste unter **Selbst prüfen** durch.

Claude Code fasst am Ende zusammen, was es getan hat, und eine Zusammenfassung kann falsch sein.
Darum endet jeder Schritt mit **Selbst prüfen**.

**Der Auto-Modus**

Claude Code läuft im Auto-Modus. Du erkennst ihn an `auto mode on` unter der Eingabezeile. Ein
zweites Sprachmodell prüft jeden Befehl, bevor er läuft.

| Was passiert | Was du tust |
|---|---|
| Der Befehl passt zum Prompt und läuft durch. | Du liest mit und vergleichst mit der Liste. |
| Claude Code fragt, ob es einen Befehl ausführen darf. | Du vergleichst mit der Liste und gibst frei. |
| Der Auto-Modus sperrt den Befehl, meist einen Deploy oder eine neue Rolle. Claude Code zeigt ihn dir mit `!` am Anfang. | Du vergleichst mit der Liste. Stimmt der Befehl, führst du ihn mit dieser Zeile selbst aus. |
| Claude Code will etwas ausführen, das nicht in der Liste steht, oder ein Fall aus **Stopp, wenn** tritt ein. | Du unterbrichst mit Esc und fragst im Chat, warum. |

Befehle, die nur lesen, sind in `.claude/settings.json` vorab erlaubt, zum Beispiel `describe`,
`list` und `get-iam-policy`. Sie laufen ohne Rückfrage und stehen nicht immer in der Liste.

**Die Zahlen**

Die Zahlen dieser Lektion stammen aus dem Oktober 2026, von der Version `20261017` des
Fahrplans. Du lädst eine neuere Version. Deine Zeilenzahlen und Grössen weichen darum leicht ab.
Gleich bleibt der Aufbau: neun Dateien im Bucket, acht Tabellen, eine Partition pro Version.

<details>
<summary>Wie sind die Prompts aufgebaut?</summary>

Jeder Prompt in diesem Kurs hat vier Teile, auch wenn er kurz ist. Am Beispiel von Prompt 1 aus
Schritt 3:

| Teil | Im Prompt |
|---|---|
| was entstehen soll | "Lege einen Service-Account ingest-sa für den Ingest-Job an." |
| was fest ist, weil andere Teile davon abhängen | "genau drei Rechte", der Name `ingest-sa`, der Bucket `<projekt-id>-raw` |
| was Claude Code nicht tun soll | "nicht auf dem Projekt" |
| woran du siehst, dass es geklappt hat | "Zeige mir am Ende, nur lesend, welche Rechte er auf dem Projekt und auf dem Bucket hat." |

Der Code in `ingest/` ist auf dieselbe Art entstanden: `ingest/SPEC.md` ist der Prompt,
`ingest/main.py` die Antwort von Claude Code, gelesen, korrigiert und dann ins Repo übernommen.
In einem Team stehen dieselben vier Teile in einem Issue, mit Tests dazu. Wie das aussieht,
zeigt [SPEC-IM-TEAM.md](SPEC-IM-TEAM.md).

</details>

---

## 1. Die Quelle

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** die Quelle kennen, bevor ein Job sie lädt: wer den Fahrplan veröffentlicht, wie
>   oft und in welcher Form.
> - **Du machst:** die Seite des Publishers im Browser öffnen. Dieser Schritt hat keinen Prompt.

Die Daten liegen bei einem System, das jemand anderes betreibt. Die Plattform
opentransportdata.swiss veröffentlicht den Schweizer Fahrplan als GTFS-Zip, zweimal pro Woche.

Öffne im Browser https://data.opentransportdata.swiss/dataset/timetable-2026-gtfs2020. Du siehst
die Liste der Versionen, die neueste zuoberst, und ganz unten den Permalink "zur aktuellen
Quelle".

| Eigenschaft der Quelle | Folge für den Job |
|---|---|
| Neue Versionen erscheinen am Montag und am Donnerstag zwischen 9 und 10 Uhr. | Der Zeitplan startet den Job an diesen Tagen um 11:00 (Schritt 7a). |
| Der Permalink führt immer zur neuesten Version. | Der Job kennt nur diese eine Adresse. Welche Version er bekommen hat, liest er am Dateinamen ab, zum Beispiel `20261017`. |
| Der Permalink leitet zweimal weiter, zuletzt auf eine signierte URL, die 60 Sekunden gilt. | Der Job holt die Datei mit einem einzigen GET und folgt den Weiterleitungen. Einen zweiten Versuch macht er nicht. |
| Die Zip ist rund 290 MB gross, entpackt 4.5 GB. `stop_times.txt` allein hat 3.7 GB. | Der Job entpackt nichts auf die Platte. Er reicht jede Datei aus der Zip direkt in den Bucket weiter. |

GTFS ist ein Format für Fahrpläne: eine Zip mit Textdateien, jede davon eine Tabelle. Der Job
lädt acht dieser Dateien.

| Datei | Inhalt |
|---|---|
| `agency.txt` | die Verkehrsbetriebe |
| `routes.txt` | die Linien |
| `trips.txt` | die Fahrten. Jede gehört zu einer Linie. |
| `stop_times.txt` | jeder Halt jeder Fahrt, mit Zeit |
| `stops.txt` | die Haltestellen |
| `calendar.txt` | an welchen Wochentagen gefahren wird |
| `calendar_dates.txt` | die Ausnahmen davon, Tag für Tag |
| `feed_info.txt` | eine Zeile über die Version selbst |

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] Auf der Seite steht zuoberst die neueste Version. Merk dir das Datum in ihrem
>   Dateinamen. Diese Version lädt der Job in Schritt 5.
> - [ ] Ganz unten steht der Permalink "zur aktuellen Quelle".

---

## 2. Den Job lesen

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** wissen, was der Job tut, bevor er in der Cloud läuft.
> - **Du machst:** `ingest/SPEC.md` und `ingest/main.py` mit Claude Code lesen. Du änderst
>   nichts.

Der Job liegt fertig im Repo. Du musst den Code nicht schreiben können. Du musst wissen, was er
tut.

```mermaid
flowchart LR
  P(["opentransportdata.swiss<br/>Permalink"])
  J["Cloud-Run-Job ingest-gtfs<br/>2 · Version 20261017<br/>aus dem Dateinamen"]
  subgraph B["Bucket daeng-KÜRZEL-XXXX-raw · raw/gtfs/version=20261017/"]
    Z["gtfs.zip<br/>das Original"]
    T["8 Dateien .txt<br/>stop_times.txt 3712.9 MB"]
  end
  subgraph Q["BigQuery · Dataset raw"]
    R["8 Tabellen, alle Spalten STRING<br/>trips$20261017<br/>2 601 990 Zeilen"]
  end
  P -- "1 · ein GET, Zip 291.5 MB" --> J
  J -- "3 · unverändert" --> Z
  J -- "4 · aus der Zip gestreamt" --> T
  T -- "5 · Load-Job pro Datei, WRITE_TRUNCATE" --> R
  classDef plain fill:#f6f8fa,stroke:#8c959f,color:#1f2328
  classDef job fill:#ddf4ff,stroke:#0969da,color:#1f2328
  class P,Z,T,R plain
  class J job
  style B fill:none,stroke:#8c959f
  style Q fill:none,stroke:#8c959f
```

Die Nummern in der Grafik sind die fünf Schritte des Jobs:

| Nr. | Schritt des Jobs | Funktion in `main.py` | Am Beispiel der Version `20261017` |
|---|---|---|---|
| 1 | die Zip holen | `download_zip` | 291.5 MB, mit einem GET |
| 2 | die Version bestimmen | `determine_version` | `20261017`, aus dem Dateinamen |
| 3 | das Original ablegen | `upload_original` | `raw/gtfs/version=20261017/gtfs.zip` |
| 4 | acht Dateien in den Bucket streamen | `upload_members` | `raw/gtfs/version=20261017/trips.txt` und sieben weitere |
| 5 | nach BigQuery laden | `load_bigquery` | `raw.trips`, Partition `20261017`, 2 601 990 Zeilen |

Schritt 1 bis 4 holen die Daten und legen sie im Bucket ab. Schritt 5 lädt sie aus dem Bucket
nach BigQuery. Die Trennung ist Absicht: Der Bucket hält das Original, und BigQuery lässt sich
daraus jederzeit neu füllen, ohne den Publisher nochmals zu fragen.

Drei Entscheidungen im Job gehören zum Data Engineering und nicht zu Python:

| Entscheidung im Job | Grund | Im Code |
|---|---|---|
| Die Zip bleibt unverändert im Bucket. | Aus dem Original lässt sich jede Version neu laden. Dieser Teil des Buckets heisst Landing Zone. | `upload_original` |
| Jede Version bekommt eine eigene Partition. Ein zweiter Lauf derselben Version ersetzt genau diese Partition. | Der Job darf beliebig oft laufen, ohne dass Zeilen doppelt vorkommen. | `WRITE_TRUNCATE` in `load_table` |
| Alle Spalten bleiben Text. | GTFS enthält Zeiten wie `25:30:00`. Typen setzt erst die Transformation in Lektion 2. | `SchemaField(column, "STRING")` |

**Was eine Partition ist**

Eine BigQuery-Tabelle kann in Partitionen geteilt sein. Jede Partition lässt sich einzeln
schreiben, ersetzen oder löschen. Eine Abfrage, die nach der Partition filtert, liest nur diese
eine und kostet nur dafür.

![Eine Partition pro Version](img/lektion-1-schritt-2-partitionen.svg)

Lauf 2 siehst du in Schritt 7b, Lauf 3 in Lektion 2, Schritt 1. Partitionen verfallen nach 90
Tagen. Die Frist zählt ab dem Datum der Version und nicht ab dem Tag des Ladens.

<details>
<summary>Warum liegt der Code schon im Repo?</summary>

Damit alle denselben Job deployen. Entstanden ist er so, wie du es in Lektion 2 mit der
Transformation selbst machst: Spezifikation an Claude Code, Code zurück, gelesen, an zwei
Stellen korrigiert, committet. In einem Team wäre die Spezifikation ein Issue. Der Code käme als
Pull Request, von einem Menschen oder einem Agenten, und erst nach einem Review ins Repo.
Massgebend ist, was im Repo steht. Was im Chat stand, zählt nicht.

</details>

**Prompt**

```text
Lies ingest/SPEC.md und ingest/main.py. Erkläre mir in fünf Punkten, was der Job tut, einen
Punkt pro Schritt, und nenne mir zu jedem Schritt die Funktion in main.py, die ihn ausführt.
Danach erkläre mir das Dockerfile in zwei Sätzen. Ändere nichts.
```

**Im Output von Claude Code**

| Frage | Das sollte Claude Code nennen |
|---|---|
| die fünf Schritte | die fünf Zeilen der Tabelle oben, jede mit ihrer Funktion |
| das Dockerfile | Es beschreibt den Container, in dem das Skript läuft: Python 3.12, die drei Bibliotheken aus `requirements.txt` und `main.py`. |

- **Stopp, wenn:** Claude Code eine Datei ändern will.

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] Claude Code hat fünf Schritte genannt, jeden mit einer Funktion aus `main.py`.
> - [ ] Öffne `ingest/main.py` und suche `WRITE_TRUNCATE`. Der Kommentar darüber sagt, dass ein
>   zweiter Lauf nur die Partition dieser Version ersetzt.
> - [ ] Du kannst sagen, was der Ordner `raw/gtfs/version=20261017/` im Bucket enthält.

---

## 3. Identitäten

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** Der Job und der Build haben je eine Identität mit genau den Rollen, die sie
>   brauchen.
> - **Du machst:** den Service-Account `ingest-sa` anlegen und ihm drei Rollen geben. Danach
>   gibst du dem Compute-Standardkonto die eine Rolle für den Build.

In Google Cloud handelt nie "das Projekt". Es handelt immer eine Identität, und sie darf nur,
was ihre Rollen erlauben. Der Job bekommt darum einen eigenen Service-Account mit genau den
Rollen, die er braucht. Das Prinzip heisst Least Privilege.

Auch der Build läuft als Identität, als Compute-Standardkonto. Dieses Konto gibt es in jedem
Projekt, und in neuen Projekten hat es absichtlich keine Rollen.

| Identität | Rolle | Wo | Wofür |
|---|---|---|---|
| `ingest-sa` | BigQuery Data Editor | Projekt | Tabellen in `raw` anlegen und schreiben |
| `ingest-sa` | BigQuery Job User | Projekt | Load-Jobs starten |
| `ingest-sa` | Storage Object Admin | nur Bucket `daeng-KÜRZEL-XXXX-raw` | Dateien im Bucket schreiben und ersetzen |
| Compute-Standardkonto | Cloud Run Builder | Projekt | das Image bauen, in Schritt 4 |

Die Prompts sagen "Rechte", die Console sagt "Rolle". Eine Rolle ist ein Bündel von Rechten.
Vergeben werden immer Rollen.

**Prompt 1: der Service-Account des Jobs**

```text
Lege einen Service-Account ingest-sa für den Ingest-Job an. Er bekommt genau drei Rechte:
BigQuery Data Editor und BigQuery Job User auf dem Projekt, Storage Object Admin nur auf dem
Bucket <projekt-id>-raw, nicht auf dem Projekt. Warte nach dem Anlegen, bis
gcloud iam service-accounts describe den Account zeigt, und vergib erst dann die Rechte.
Zeige mir am Ende, nur lesend, welche Rechte er auf dem Projekt und auf dem Bucket hat.
```

**Befehle**

```bash
gcloud iam service-accounts create ingest-sa --display-name="Ingest-Job GTFS"

gcloud iam service-accounts describe \
  ingest-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com

gcloud projects add-iam-policy-binding daeng-KÜRZEL-XXXX \
  --member="serviceAccount:ingest-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com" \
  --role="roles/bigquery.dataEditor"

gcloud projects add-iam-policy-binding daeng-KÜRZEL-XXXX \
  --member="serviceAccount:ingest-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com" \
  --role="roles/bigquery.jobUser"

gcloud storage buckets add-iam-policy-binding gs://daeng-KÜRZEL-XXXX-raw \
  --member="serviceAccount:ingest-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com" \
  --role="roles/storage.objectAdmin"
```

**Im Output von Claude Code**

- **Muss vorkommen:** die Adresse `ingest-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com` und am
  Ende drei Rollen: `roles/bigquery.dataEditor` und `roles/bigquery.jobUser` auf dem Projekt,
  `roles/storage.objectAdmin` auf dem Bucket.
- **Darf abweichen:** Claude Code liest die Rollen des Buckets ohne `--filter` und sucht die
  Zeile mit `grep`. Das ist richtig, denn `gcloud storage buckets get-iam-policy` kennt
  `--filter` nicht.
- **Darf abweichen:** Das Vergeben einer Rolle scheitert mit `does not exist`, weil IAM den
  neuen Account noch nicht überall kennt. Warte eine Minute und lass Claude Code nur die Befehle
  für die Rollen wiederholen.
- **Stopp, wenn:** `roles/storage.objectAdmin` auf dem Projekt vergeben werden soll und nicht
  auf dem Bucket, oder wenn eine vierte Rolle dazukommt.

**Prompt 2: die Identität des Builds**

```text
Der nächste Schritt baut ein Container-Image aus ingest/. Der Build läuft als
Compute-Standardkonto des Projekts (Projektnummer-compute@developer.gserviceaccount.com).
Gib diesem Konto die Rolle Cloud Run Builder auf dem Projekt, sonst nichts. Erkläre mir in
einem Satz, warum das nötig ist.
```

**Befehle**

```bash
gcloud projects add-iam-policy-binding daeng-KÜRZEL-XXXX \
  --member="serviceAccount:PROJEKTNUMMER-compute@developer.gserviceaccount.com" \
  --role="roles/run.builder"
```

**Im Output von Claude Code**

- **Muss vorkommen:** `roles/run.builder` für
  `PROJEKTNUMMER-compute@developer.gserviceaccount.com` und ein Satz dazu, warum das nötig ist.
- **Stopp, wenn:** das Konto eine weitere Rolle bekommen soll, zum Beispiel `roles/editor`.

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] [IAM](https://console.cloud.google.com/iam-admin/serviceaccounts) → Dienstkonten:
>   `ingest-sa` steht in der Liste.
> - [ ] [IAM](https://console.cloud.google.com/iam-admin/iam) → IAM: `ingest-sa` hat zwei
>   Rollen, das Compute-Standardkonto hat "Cloud Run Builder". Die dritte Rolle von `ingest-sa`
>   hängt am Bucket und steht darum nicht auf dieser Seite.
> - [ ] In der Ausgabe von Prompt 1 steht für den Bucket genau eine Zeile mit
>   `roles/storage.objectAdmin`.

**Einordnung**

Die Rolle für den Bucket hängt am Bucket und nicht am Projekt. `ingest-sa` kann darum in keinen
anderen Bucket deines Projekts schreiben, auch nicht in den, den gcloud in Schritt 4 für den
Quellcode anlegt.

---

## 4. Bauen und deployen

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** Der Job `ingest-gtfs` existiert in Cloud Run und läuft als `ingest-sa`.
> - **Du machst:** eine Ablage für Images anlegen und den Job aus dem Quellcode deployen.
> - **Wartezeit:** Der Build dauert zwei bis drei Minuten.

Der Job läuft nicht auf deinem Rechner. Er läuft als Container in Cloud Run, und drei Dienste
sind daran beteiligt:

| Dienst | Was er hier tut |
|---|---|
| Cloud Build | baut aus `ingest/Dockerfile` ein Image |
| Artifact Registry | bewahrt das Image auf, in der Ablage `cloud-run-source-deploy` |
| Cloud Run | führt das Image als Job aus: starten, arbeiten, beenden |

Ein Job hat keinen Server, der wartet. Er kostet nichts, solange er nicht läuft.

**Prompt**

```text
Lege in Artifact Registry eine Docker-Ablage namens cloud-run-source-deploy in europe-west6
an. Deploye dann ingest/ als Cloud-Run-Job ingest-gtfs in europe-west6, gebaut aus dem
Quellcode mit dem Dockerfile, mit dem Service-Account ingest-sa, 2 GiB Speicher, 1 CPU,
30 Minuten Timeout, ohne automatische Wiederholung bei Fehlern. Das Bauen dauert zwei bis
drei Minuten.
```

**Befehle**

```bash
gcloud artifacts repositories create cloud-run-source-deploy \
  --repository-format=docker --location=europe-west6

gcloud run jobs deploy ingest-gtfs --source ingest --region europe-west6 \
  --service-account=ingest-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com \
  --memory=2Gi --cpu=1 --task-timeout=30m --max-retries=0
```

**Während du wartest:** [Cloud Build](https://console.cloud.google.com/cloud-build/builds) →
Verlauf zeigt den laufenden Build.

**Im Output von Claude Code**

- **Muss vorkommen:** die Ablage `cloud-run-source-deploy` in `europe-west6`, ein Build und am
  Ende eine Meldung von gcloud mit `Job [ingest-gtfs]` und `deployed`.
- **Darf abweichen:** Der Auto-Modus sperrt den Deploy. Dann führst du den Befehl mit der
  `!`-Zeile aus, die Claude Code anbietet.
- **Darf abweichen:** Der Build scheitert mit `does not have storage.objects.get access`. Die
  Rolle aus Schritt 3 gilt dann noch nicht überall. Warte eine Minute und lass Claude Code den
  Deploy wiederholen.
- **Stopp, wenn:** der Befehl `gcloud run deploy` ohne `jobs` lautet. Das wäre ein Dienst mit
  einer Adresse und kein Job.
- **Stopp, wenn:** `--max-retries=0` fehlt. Scheitert der Job, soll Cloud Run ihn nicht von
  selbst wiederholen.

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] [Artifact Registry](https://console.cloud.google.com/artifacts) →
>   `cloud-run-source-deploy`: Das Image liegt darin.
> - [ ] [Cloud Run](https://console.cloud.google.com/run/jobs) → Jobs: `ingest-gtfs` steht in
>   der Liste, noch ohne Ausführung.
> - [ ] [Cloud Storage](https://console.cloud.google.com/storage/browser) → Buckets: Es gibt
>   einen zweiten Bucket, `run-sources-daeng-KÜRZEL-XXXX-europe-west6`. gcloud hat ihn angelegt,
>   um deinen Quellcode zum Build zu bringen. Er bleibt klein.

---

## 5. Einmal laufen lassen

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** Der Fahrplan liegt im Bucket und in BigQuery.
> - **Du machst:** den Job von Hand starten und ihm in den Logs zusehen.
> - **Wartezeit:** Der Lauf dauert zweieinhalb bis drei Minuten.

Der erste Lauf ist der Test. Du startest ihn von Hand und liest in den Logs mit, was der Job
tut.

**Prompt**

```text
Starte den Job ingest-gtfs einmal, ohne auf das Ende zu warten. Nenne mir den Namen der
Execution und den Link zu den Logs in der Console.
```

**Befehle**

```bash
gcloud run jobs execute ingest-gtfs --region europe-west6
```

**Im Output von Claude Code**

- **Muss vorkommen:** der Name der Execution. Er beginnt mit `ingest-gtfs-`. Dazu ein Link zu
  den Logs oder der Pfad dorthin.
- **Darf abweichen:** Claude Code wartet trotzdem auf das Ende des Laufs oder liest die Logs
  selbst vor. Beides schadet nicht.
- **Stopp, wenn:** Claude Code den Job vor dem Start nochmals deployen oder ändern will.

**Während du wartest:** [Cloud Run](https://console.cloud.google.com/run/jobs) → Jobs →
`ingest-gtfs` → Ausführungen. Klick auf die Execution und dann auf Logs.

**In den Logs der Execution**

Der Job schreibt eine Zeile pro Ereignis. Bei dir stehen ein neueres Datum und andere
Zeilenzahlen.

```text
Quelle https://data.opentransportdata.swiss/dataset/timetable-2026-gtfs2020/permalink,
  Version 20261017, Zip 291.5 MB
gs://daeng-KÜRZEL-XXXX-raw/raw/gtfs/version=20261017/agency.txt  0.0 MB
... acht Zeilen, stop_times.txt mit 3712.9 MB braucht am längsten
agency$20261017  474 Zeilen
... acht Zeilen, stop_times$20261017 mit 42243848 Zeilen
Fertig: Version 20261017 in daeng-KÜRZEL-XXXX.raw
```

| Zeile im Log | Schritt des Jobs | Wie oft |
|---|---|---|
| `Quelle ..., Version ..., Zip ... MB` | 1 und 2 | einmal, am Anfang |
| `gs://...  ... MB` | 4 | achtmal, eine Zeile pro Datei. `stop_times.txt` braucht am längsten. |
| `...$20261017  ... Zeilen` | 5 | achtmal, eine Zeile pro Tabelle |
| `Fertig: Version ... in ...` | | einmal, am Ende |

Schritt 3 des Jobs, das Ablegen der Zip, schreibt keine Zeile.

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] Die Execution hat ein grünes Häkchen.
> - [ ] In den Logs beginnt die erste Zeile mit `Quelle` und die letzte mit `Fertig: Version`.
>   Dazwischen stehen acht Zeilen mit `gs://` und acht Zeilen, die auf `Zeilen` enden.
> - [ ] In der Spalte "Ausgeführt von" steht dein ZHAW-Konto. Merk dir das für Schritt 7a.

---

## 6. Was angekommen ist

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** sehen, was der Lauf im Bucket und in BigQuery hinterlassen hat.
> - **Du machst:** Executions, Dateien, Tabellen und Partitionen anzeigen lassen. Alle Befehle
>   lesen nur.

Ein grünes Häkchen sagt, dass der Job durchgelaufen ist. Ob das Richtige angekommen ist, siehst
du an drei Stellen: im Bucket, in BigQuery und im Lineage-Graph.

**Prompt**

```text
Nur lesend: zeige mir die Executions des Jobs ingest-gtfs, den Inhalt von
gs://<projekt-id>-raw/raw/gtfs/ mit Grössen, die Tabellen im Dataset raw, und pro Tabelle die
Partitionen mit Zeilenzahl aus INFORMATION_SCHEMA.PARTITIONS.
```

**Befehle**

```bash
gcloud run jobs executions list --job ingest-gtfs --region europe-west6

gcloud storage ls -l gs://daeng-KÜRZEL-XXXX-raw/raw/gtfs/version=20261017/

bq ls raw

bq query --use_legacy_sql=false \
  'SELECT table_name, partition_id, total_rows
   FROM raw.INFORMATION_SCHEMA.PARTITIONS
   WHERE partition_id != "__NULL__" ORDER BY 1'
```

Im zweiten Befehl steht bei dir das Datum deiner Version und nicht `20261017`.

**Im Output von Claude Code**

- **Muss vorkommen:** eine Execution, neun Dateien im Ordner deiner Version, acht Tabellen in
  `raw` und pro Tabelle genau eine Partition.
- **Darf abweichen:** die Zeilenzahlen und Grössen. Die Tabelle zeigt die Werte der Version
  `20261017`.
- **Darf abweichen:** Claude Code führt die Abfrage zuerst als Dry run aus und nennt die Bytes.
  Das verlangt `CLAUDE.md` vor manchen Abfragen.
- **Stopp, wenn:** Claude Code etwas anderes als lesende Befehle ausführen will.

| Tabelle | Zeilen in der Version `20261017` |
|---|---|
| `stop_times` | 42 243 848 |
| `calendar_dates` | 10 909 747 |
| `trips` | 2 601 990 |
| `stops` | 104 831 |
| `calendar` | 88 917 |
| `routes` | 5 187 |
| `agency` | 474 |
| `feed_info` | 1 |

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] [Cloud Storage](https://console.cloud.google.com/storage/browser) → Buckets →
>   `daeng-KÜRZEL-XXXX-raw` → `raw/gtfs/` → Ordner deiner Version: neun Dateien, darunter die
>   unveränderte `gtfs.zip`. Bei der Version `20261017` waren es zusammen 4.39 GiB.
> - [ ] [BigQuery](https://console.cloud.google.com/bigquery) → `raw`: acht Tabellen. Jede hat
>   genau eine Partition, mit dem Datum deiner Version.
> - [ ] `raw` → `stop_times` → Tab **Lineage**: links der Bucket, rechts die Tabelle, dazwischen
>   der Load-Job.

**Einordnung**

Den Lineage-Graph hat niemand gebaut. BigQuery zeichnet ihn auf, weil die Lineage-API im Projekt
aktiv ist und jeder Load-Job seine Quelle nennt.

---

## 7a. Zeitplan

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** Cloud Scheduler startet den Job am Montag und am Donnerstag um 11:00, mit einer
>   Identität, die nur diesen einen Job starten darf.
> - **Du machst:** den Service-Account `scheduler-sa` und den Zeitplan `ingest-gtfs-schedule`
>   anlegen und den Zeitplan einmal von Hand auslösen.
> - **Wartezeit:** Der ausgelöste Lauf dauert zweieinhalb bis drei Minuten. Du wartest in
>   Schritt 7b darauf.

Im Betrieb startet niemand den Job von Hand. Cloud Scheduler startet ihn am Montag und am
Donnerstag um 11:00, eine Stunde nachdem der Publisher veröffentlicht hat.

| Teil | Name | Was du dazu wissen musst |
|---|---|---|
| Identität | `scheduler-sa` | Sie hat genau eine Rolle: Cloud Run Invoker auf dem Job `ingest-gtfs`. Auf dem Projekt hat sie keine. |
| Zeitplan | `ingest-gtfs-schedule` | `0 11 * * 1,4` in der Zeitzone Europe/Zurich: Minute 0, Stunde 11, Wochentag 1 und 4, also Montag und Donnerstag |
| Aufruf | der Endpunkt `:run` der Run-API | Cloud Scheduler schickt ein POST an diese Adresse und meldet sich dabei als `scheduler-sa` an. |

Im Prompt und in der Console heisst der Zeitplan Scheduler-Job. Dieser Text sagt Zeitplan, damit
"Job" immer den Cloud-Run-Job meint.

**Prompt**

```text
Lege einen Service-Account scheduler-sa an. Er bekommt genau ein Recht: Cloud Run Invoker auf
dem Job ingest-gtfs, nicht auf dem Projekt. Warte nach dem Anlegen, bis describe ihn zeigt.
Lege dann einen Cloud-Scheduler-Job ingest-gtfs-schedule in europe-west6 an, der den
Cloud-Run-Job über dessen :run-Endpunkt der Run-API startet, authentifiziert per OAuth mit
scheduler-sa. Zeitplan: Montag und Donnerstag um 11:00 Europe/Zurich. Löse den Scheduler-Job
danach einmal von Hand aus, ohne zu warten, und nenne mir die neue Execution.
```

**Befehle**

```bash
gcloud iam service-accounts create scheduler-sa --display-name="Scheduler"

gcloud run jobs add-iam-policy-binding ingest-gtfs --region=europe-west6 \
  --member="serviceAccount:scheduler-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com" \
  --role="roles/run.invoker"

gcloud scheduler jobs create http ingest-gtfs-schedule --location=europe-west6 \
  --schedule="0 11 * * 1,4" --time-zone="Europe/Zurich" \
  --uri="https://run.googleapis.com/v2/projects/daeng-KÜRZEL-XXXX/locations/europe-west6/jobs/ingest-gtfs:run" \
  --http-method=POST \
  --oauth-service-account-email="scheduler-sa@daeng-KÜRZEL-XXXX.iam.gserviceaccount.com"

gcloud scheduler jobs run ingest-gtfs-schedule --location=europe-west6
```

**Im Output von Claude Code**

- **Muss vorkommen:** `scheduler-sa` mit `roles/run.invoker` auf dem Job `ingest-gtfs`, der
  Zeitplan mit `0 11 * * 1,4` und `Europe/Zurich`, und der Name einer neuen Execution.
- **Darf abweichen:** Das Auslösen von Hand startet gelegentlich zwei Executions. Beide laden
  dieselbe Version in dieselbe Partition, am Ergebnis ändert das nichts.
- **Stopp, wenn:** `roles/run.invoker` auf dem Projekt vergeben werden soll, mit
  `gcloud projects add-iam-policy-binding`. Dann dürfte `scheduler-sa` jeden Job im Projekt
  starten.

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] [Cloud Scheduler](https://console.cloud.google.com/cloudscheduler):
>   `ingest-gtfs-schedule` ist aktiviert. Als nächste Ausführung steht der nächste Montag oder
>   Donnerstag um 11:00.
> - [ ] [Cloud Run](https://console.cloud.google.com/run/jobs) → Jobs → `ingest-gtfs` →
>   Ausführungen: eine neue Execution. In der Spalte "Ausgeführt von" steht `scheduler-sa`. In
>   Schritt 5 stand dort dein ZHAW-Konto.

---

## 7b. Der zweite Lauf

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** sehen, dass ein zweiter Lauf derselben Version nichts verdoppelt.
> - **Du machst:** warten, bis der Lauf aus Schritt 7a fertig ist, und die Zeilenzahlen nochmals
>   anzeigen lassen.
> - **Wartezeit:** zweieinhalb bis drei Minuten ab dem Auslösen in Schritt 7a.

Der Publisher hat seit Schritt 5 in aller Regel nichts Neues veröffentlicht. Der Lauf aus
Schritt 7a hat darum dieselbe Version nochmals geladen. Warte, bis seine Execution ein grünes
Häkchen hat, und gib dann den Prompt.

**Prompt**

```text
Nur lesend: Zeilenzahl pro Tabelle und Partition aus INFORMATION_SCHEMA.PARTITIONS.
```

**Befehle**

Claude Code führt dieselbe Abfrage aus wie am Ende von Schritt 6.

**Im Output von Claude Code**

- **Muss vorkommen:** acht Tabellen mit je einer Partition und dieselben Zeilenzahlen wie in
  Schritt 6.
- **Darf abweichen:** Hat der Publisher zwischen Schritt 5 und Schritt 7a eine neue Version
  veröffentlicht, hat jede Tabelle zwei Partitionen. Die Grafik aus Schritt 2 zeigt diesen Fall
  rechts.
- **Stopp, wenn:** Claude Code etwas anderes als eine Abfrage ausführen will.

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] [Cloud Run](https://console.cloud.google.com/run/jobs) → Jobs → `ingest-gtfs` →
>   Ausführungen: zwei oder drei Executions, alle mit grünem Häkchen.
> - [ ] Die Zeilenzahlen sind dieselben wie in Schritt 6, und jede Tabelle hat weiterhin eine
>   Partition.

**Einordnung**

Der zweite Lauf hat die Partition ersetzt und nichts angehängt. Der Load-Job schreibt mit
`WRITE_TRUNCATE` in genau diese Partition, wie in der Mitte der Grafik aus Schritt 2. Mit
Anhängen stünden in `raw.trips` jetzt doppelt so viele Zeilen, bei der Version `20261017` also 5
203 980 und nicht 2 601 990. Der Job darf darum beliebig oft laufen: nach einem Fehler, nach
einem Timeout oder aus Versehen doppelt.

---

## 8. Qualität prüfen

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** Fünf Regeln prüfen `raw.trips`, und das Ergebnis jeder Regel steht in einer
>   Tabelle.
> - **Du machst:** die Regeln lesen, deine Projekt-ID in die Regeldatei einsetzen, den Scan
>   `trips-quality` anlegen und starten.
> - **Wartezeit:** Der Scan läuft zwei bis drei Minuten.

Dass Zeilen angekommen sind, heisst nicht, dass sie brauchbar sind. Regeln auf den Rohdaten
fangen Fehler ab, bevor jemand mit den Daten rechnet. Die Prüfung übernimmt Dataplex, der Dienst
für Datenqualität in Google Cloud.

Die Regeln stehen in einer Datei im Repo, `checks/trips_quality.yaml`. Wer eine Regel ändert,
ändert diese Datei, und die Änderung ist nachvollziehbar.

| Regel | Was sie prüft | Geprüft wird |
|---|---|---|
| `trip-id-not-null` | Jede Fahrt hat eine `trip_id`. Ohne sie lassen sich die Halte aus `stop_times` keiner Fahrt zuordnen. | jede Zeile |
| `route-id-not-null` | Jede Fahrt hat eine `route_id`. Ohne sie fehlt die Linie. | jede Zeile |
| `service-id-not-null` | Jede Fahrt hat eine `service_id`. Ohne sie fehlen die Tage, an denen sie fährt. | jede Zeile |
| `trip-id-unique-per-version` | Eine `trip_id` kommt in einer Version nur einmal vor. | pro Version |
| `min-one-million-rows-per-version` | Jede Version hat mindestens eine Million Zeilen. So fällt ein abgebrochener Download auf. | pro Version |

`raw.trips` hält mehrere Versionen, eine pro Partition. Zwei Regeln prüfen darum pro Version und
nicht über die ganze Tabelle. Mit den zwei Versionen aus der Grafik in Schritt 2 sieht der
Unterschied so aus:

| Regel | über die ganze Tabelle geprüft | pro Version geprüft |
|---|---|---|
| `trip_id` ist eindeutig | scheitert ab der zweiten Version, obwohl die Daten in Ordnung sind. Dieselbe Fahrt steht in `20261014` und in `20261017`. | besteht |
| mindestens eine Million Zeilen | besteht immer. Zwei Versionen haben zusammen 5.2 Millionen Zeilen, und eine dritte mit nur 400 000 Zeilen fiele darin nicht auf. | Die zu kleine Version fällt auf. |

Heute startest du den Scan von Hand. Er warnt niemanden. Er schreibt sein Ergebnis in die
Tabelle `checks.trips_quality` und in den Katalog. In Lektion 2 startet ein Workflow den Scan
nach jedem Laden, und transformiert wird erst, wenn der Scan besteht. Ein Alarm per E-Mail kommt
dort ebenfalls dazu.

**Prompt 1: die Regeln lesen, die Projekt-ID einsetzen**

```text
Lies checks/trips_quality.yaml und erkläre mir jede der fünf Regeln in einem Satz: was sie
prüft und warum zwei davon pro Version prüfen statt über die ganze Tabelle. Dann ersetze in
der Datei die Projekt-ID daeng-pect-olw5 überall durch meine Projekt-ID. Ändere sonst nichts.
```

Dieser Prompt führt keinen Befehl aus. Claude Code ändert eine Datei.

**Im Output von Claude Code**

| Frage | Das sollte Claude Code nennen |
|---|---|
| die fünf Regeln | die fünf Zeilen der ersten Tabelle oben |
| warum zwei Regeln pro Version prüfen | `raw.trips` hält mehrere Versionen. Dieselbe `trip_id` kommt in jeder Version vor, und die alten Versionen würden eine zu kleine neue verdecken. |

- **Muss vorkommen:** drei geänderte Zeilen in `checks/trips_quality.yaml`, zwei in den
  SQL-Regeln und eine bei `resultsTable`. Dort steht jetzt deine Projekt-ID.
- **Darf abweichen:** Claude Code merkt an, dass das Dataset `checks` noch nicht existiert. Das
  stimmt, Prompt 2 legt es an.
- **Stopp, wenn:** Claude Code an der Datei mehr ändert als die Projekt-ID.

**Prompt 2: den Scan anlegen und starten**

Der Prompt beginnt mit dem Service Agent von Dataplex. Ein Service Agent ist ein Konto, das
Google selbst verwaltet und mit dem der Dienst in deinem Projekt arbeitet. In einem neuen
Projekt gibt es ihn noch nicht.

```text
Lege den Service Agent für Dataplex an (gcloud beta services identity create), in einem
frischen Projekt gibt es ihn noch nicht. Lege dann das Dataset checks in europe-west6 an.
Lege danach einen Dataplex-Data-Quality-Scan trips-quality in europe-west6 auf die Tabelle
raw.trips an, mit dem Regelwerk checks/trips_quality.yaml. Starte den Scan, warte bis er
fertig ist, und zeige mir das Ergebnis pro Regel sowie eine Abfrage auf checks.trips_quality.
```

**Befehle**

```bash
bq mk --location=europe-west6 checks

gcloud beta services identity create --service=dataplex.googleapis.com

gcloud dataplex datascans create data-quality trips-quality --location=europe-west6 \
  --data-source-resource="//bigquery.googleapis.com/projects/daeng-KÜRZEL-XXXX/datasets/raw/tables/trips" \
  --data-quality-spec-file=checks/trips_quality.yaml

gcloud dataplex datascans run trips-quality --location=europe-west6

gcloud dataplex datascans jobs list --datascan=trips-quality --location=europe-west6

gcloud dataplex datascans jobs describe JOB-ID --datascan=trips-quality \
  --location=europe-west6 --view=FULL

bq query --use_legacy_sql=false \
  'SELECT rule_name, rule_passed, rule_rows_evaluated, rule_rows_passed
   FROM checks.trips_quality
   ORDER BY job_start_time DESC, rule_name LIMIT 5'
```

**Im Output von Claude Code**

- **Muss vorkommen:** fünf Regeln, alle bestanden, Gesamtwert 100. In der Abfrage auf
  `checks.trips_quality` steht `rule_passed` fünfmal auf `true`.
- **Darf abweichen:** Die Spalte mit dem Prozentwert zeigt bei den zwei Regeln pro Version 0. So
  verhält sich Dataplex bei Regeln, die eine SQL-Abfrage sind. Massgebend ist `rule_passed`.
- **Darf abweichen:** Das Anlegen des Scans scheitert mit
  `The Dataplex service account ... was not found`. Der Service Agent war dann noch nicht
  bereit. Warte eine Minute und lass Claude Code nur das Anlegen des Scans wiederholen.
- **Stopp, wenn:** Claude Code eine Regel ändern will, damit der Scan besteht.

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] Öffne `checks/trips_quality.yaml` und suche `daeng-pect-olw5`. Die ID kommt nicht mehr
>   vor.
> - [ ] [BigQuery](https://console.cloud.google.com/bigquery) → `raw` → `trips` → Tab
>   **Data Quality**: der Report des Scans, fünf Regeln, alle bestanden.
> - [ ] `checks` → `trips_quality` → Vorschau: fünf Zeilen, `rule_passed` ist überall `true`.

Du hast eine Datei im Repo geändert. Das ist in Ordnung. Committe sie nicht, sie bleibt so in
deinem Klon, und Lektion 4 arbeitet mit ihr weiter.

---

## 9. Was jetzt läuft

| In deinem Projekt | Zustand |
|---|---|
| Cloud-Run-Job `ingest-gtfs` | startet am Montag und am Donnerstag um 11:00 von selbst |
| Bucket `daeng-KÜRZEL-XXXX-raw` | hält pro Version die Zip und acht Dateien |
| Dataset `raw` | acht Tabellen, eine Partition pro Version. Partitionen verfallen nach 90 Tagen. |
| Scan `trips-quality` | läuft, wenn du ihn startest. Das Ergebnis steht in `checks.trips_quality`. |

**Wer was darf**

| Identität | Rolle | Wo |
|---|---|---|
| `ingest-sa` | BigQuery Data Editor, BigQuery Job User | Projekt |
| `ingest-sa` | Storage Object Admin | Bucket `daeng-KÜRZEL-XXXX-raw` |
| `scheduler-sa` | Cloud Run Invoker | Job `ingest-gtfs` |
| Compute-Standardkonto | Cloud Run Builder | Projekt |

Im Repo liegen die Spezifikation und der Code des Jobs, die Regeln des Scans und die
Einstellungen für Claude Code. Du hast keine Zeile Code geschrieben und eine Datei geändert,
`checks/trips_quality.yaml`.

**Was in der Industrie an denselben Stellen steht**

| Hier | Dort |
|---|---|
| ein eigener Job für eine Quelle, die eine Datei ist | dlt, Airbyte oder Fivetran, vor allem für Quellen mit einer API |
| Dataplex-Scan | Great Expectations, Soda, Monte Carlo |

Die Ideen sind dieselben: das Original behalten, pro Version laden, wiederholbar laden, prüfen.

Lektion 2 macht aus den Rohdaten die Antwort: eine Transformation mit dbt, ein Workflow, der die
Teile verbindet, und ein Alarm, wenn etwas scheitert. Wenn du dbt noch nicht kennst, lies vorher
den [Exkurs zu dbt](EXKURS-DBT.md).

---

## Übungen

### Übung 1: eine Regel von Hand

Die Regel `min-one-million-rows-per-version` ist eine SQL-Abfrage. Sie besteht, wenn die Abfrage
keine Zeile liefert.

1. Suche die Abfrage in `checks/trips_quality.yaml` und lass Claude Code sie ausführen. Wie
   viele Zeilen liefert sie?
2. Lass Claude Code dieselbe Abfrage mit `3000000` statt `1000000` ausführen, ohne die Datei zu
   ändern. Was liefert sie jetzt? Was hiesse das für den Scan?
3. Nach einigen Wochen zeigt die Console für `raw.trips` über zehn Millionen Zeilen. Ein Kollege
   schlägt darum vor, die Schwelle auf drei Millionen zu erhöhen. Was übersieht er?

<details>
<summary>Antworten</summary>

1. Keine. Jede Version hat mehr als eine Million Zeilen, die Regel besteht.
2. Eine Zeile pro Version, mit dem Datum der Version und ihrer Zeilenzahl, rund 2.6 Millionen.
   Jede gelieferte Zeile ist eine Version mit zu wenig Zeilen. Der Scan würde scheitern.
3. Die Regel zählt pro Version und nicht pro Tabelle. Die Tabelle wächst mit jeder Version, eine
   einzelne Version bleibt bei rund 2.6 Millionen Zeilen. Mit der Schwelle drei Millionen fiele
   jede Lieferung durch. Mit diesem Vorfall beginnt Lektion 4.

</details>

### Übung 2: ein dritter Lauf

Starte den Job nochmals von Hand, mit dem Prompt aus Schritt 5, und warte, bis die Execution ein
grünes Häkchen hat.

1. Was ändert sich an den Zeilenzahlen in `raw`?
2. Sieh dir im Bucket den Ordner deiner Version an. Woran erkennst du, dass die Dateien neu
   geschrieben wurden?
3. Wer hat diese Execution gestartet? Wo steht das?

<details>
<summary>Antworten</summary>

1. Nichts. Der Lauf ersetzt die Partition deiner Version, wie in Schritt 7b. Nur wenn der
   Publisher inzwischen eine neue Version veröffentlicht hat, kommt eine zweite Partition dazu.
2. Am Zeitpunkt der letzten Änderung. Er steht bei jeder Datei und ist jetzt der Zeitpunkt des
   dritten Laufs. Die Grössen sind dieselben.
3. Dein ZHAW-Konto. Es steht in der Spalte "Ausgeführt von" der Execution. Beim Lauf aus Schritt
   7a stand dort `scheduler-sa`.

</details>

---

## Wenn etwas schiefgeht

| Schritt | Symptom | Ursache | Was tun |
|---|---|---|---|
| alle | `Reauthentication required` oder `token expired` bei einem gcloud-Befehl | Die Anmeldung ist abgelaufen. | Du meldest dich in einem zweiten Terminal neu an, mit `gcloud auth login`, bei Fehlern aus Programmen mit `gcloud auth application-default login`. Gib danach in Claude Code den Prompt nochmals. Claude Code muss dafür nicht neu gestartet werden. |
| 3 | `unrecognized arguments: --filter` bei `gcloud storage buckets get-iam-policy` | Dieser Befehl kennt `--filter` nicht, anders als `gcloud projects get-iam-policy`. | Claude Code schlägt vor, die Policy ohne Filter zu lesen und mit `grep` zu durchsuchen. Das ist richtig. Lass es den Befehl ausführen. |
| 3, 7a | `Service account ... does not exist` beim Vergeben einer Rolle | Der Account ist gerade erst angelegt. IAM kennt ihn noch nicht überall. | Eine Minute warten. Dann lässt du Claude Code nur die Befehle für die Rollen wiederholen. |
| 4 | Der Build scheitert mit `does not have storage.objects.get access`. | Das Compute-Standardkonto hat die Rolle Cloud Run Builder noch nicht (Schritt 3, Prompt 2), oder sie gilt noch nicht überall. | Eine Minute warten. Dann lässt du Claude Code den Deploy wiederholen. |
| 7a | zwei Executions nach einem Auslösen von Hand | Das kommt beim Auslösen von Hand gelegentlich vor. | Nichts. Beide laden dieselbe Version in dieselbe Partition. |
| 8 | `The Dataplex service account ... required for this operation was not found` beim Anlegen des Scans | In einem neuen Projekt gibt es den Service Agent von Dataplex noch nicht. Google legt ihn nicht immer rechtzeitig von selbst an. | Lass Claude Code den Befehl ausführen, den die Meldung nennt: `gcloud beta services identity create --service=dataplex.googleapis.com`. Warte danach eine Minute und lass es nur das Anlegen des Scans wiederholen. Das Dataset `checks` gibt es dann schon. |
| 8 | Dataplex meldet `Unrecognized name _PARTITIONDATE`. | In den zwei SQL-Regeln steht der volle Tabellenname und nicht `${data()}`. Meist ist dort die Projekt-ID falsch eingesetzt. | Öffne `checks/trips_quality.yaml` und prüfe die zwei Zeilen mit `FROM`. |
| 8 | Der Tab **Data Quality** ist leer. | Der Scan ist noch nicht fertig, oder die Seite zeigt einen alten Stand. | Die Seite neu laden. Die Ergebnisse stehen in jedem Fall in `checks.trips_quality`. |
| alle | Claude Code sagt, ein Befehl sei gesperrt, und nennt den Auto-Modus. | Der Auto-Modus lässt diesen Befehl nicht zu. Ein Fehler liegt nicht vor. | Den Befehl lesen, mit der Liste vergleichen und mit der `!`-Zeile ausführen, die Claude Code anbietet. Oder du gibst in Claude Code `/permissions` ein: Im Reiter "Recently denied" gibt `r` den Befehl von Hand frei. Sperrt der Auto-Modus dreimal hintereinander, pausiert er, und Claude Code fragt wieder vor jedem Befehl. |
| alle | Claude Code will etwas ausführen, das nicht in der Liste steht. | | Mit Esc unterbrechen oder nicht freigeben. Frag im Chat, warum. |
