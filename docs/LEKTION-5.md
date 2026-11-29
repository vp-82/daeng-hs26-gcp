# Lektion 5: Die Pipeline aus einer Beschreibung

> [!CAUTION]
> **Diese Lektion braucht einen Abbau.** In Schritt 1 startest du eine Airflow-Umgebung. Sie
> kostet rund 1 USD pro Stunde, auch wenn nichts läuft, und zwar so lange, bis du sie in
> [Schritt 10: Abbauen](#10-abbauen) wieder zerstörst. Brichst du die Lektion vorher ab,
> gehst du trotzdem zu Schritt 10. Eine vergessene Umgebung braucht dein Guthaben in rund
> zwei Tagen auf.

> [!NOTE]
> **Am Ende dieser Lektion**
> - hast du die Pipeline aus Lektion 1 und 2 in einem zweiten Projekt aufgebaut, aus Dateien
>   im Repo: 34 Ressourcen mit Terraform, zwei Images mit Cloud Build, ein Zeitplan in
>   Airflow.
> - zeigt der Mart im neuen Projekt dieselben Zahlen wie in deinem Projekt aus Lektion 1
>   und 2.
> - hast du eine Einstellung über die Beschreibung geändert und eine Änderung von Hand mit
>   einem Plan gefunden und zurückgenommen.
> - ist das neue Projekt wieder leer und kostet nichts mehr.
> - kannst du sagen, was an einer Datenplattform aus einer Beschreibung entsteht und was
>   Menschen schreiben.

## Worum es geht

In Lektion 1 und 2 ist die Pipeline Befehl für Befehl entstanden: ein Prompt, einige
`gcloud`-Befehle, ein Blick in die Console. Was heute in deinem Projekt steht, ist das
Ergebnis dieser Befehle. In keiner Datei steht, wie das Projekt aussehen soll. Wer dieselbe
Pipeline ein zweites Mal braucht, für einen Test oder nach einem Fehler, wiederholt die
Befehle. [SCHNELLSTART.md](SCHNELLSTART.md) tut das in acht Prompts.

Heute baust du dieselbe Pipeline in einem zweiten Projekt aus einer Beschreibung. Dateien im
Ordner `infra/` halten fest, was existieren soll: Datasets, Service-Accounts, Rollen, Jobs.
Terraform vergleicht diese Beschreibung mit dem Projekt, zeigt den Unterschied als Plan und
legt an, was fehlt. Den Zeitplan übernimmt Airflow anstelle von Workflows und Scheduler. Die
Pipeline ist dort eine Python-Datei, eine DAG.

Terraform, dbt und Airflow sind keine Produkte von Google. Es gibt sie in jeder Cloud, und
viele Firmen arbeiten mit dieser Kombination. Die Dateien von heute gelten nur für Google
Cloud, der Ablauf ist überall derselbe. Was die drei Programme sind und wozu man sie braucht,
steht in je einem Exkurs von fünf Minuten: [Terraform](EXKURS-TERRAFORM.md),
[dbt](EXKURS-DBT.md) und [Airflow](EXKURS-AIRFLOW.md).

Ein einzelner Befehl legt heute 17 Ressourcen an. Er ist trotzdem nur ein Schritt in einem
Lebenszyklus: beschreiben, planen, anwenden, laufen lassen, ändern, Abweichungen finden,
abbauen. Du gehst diesen Lebenszyklus einmal ganz durch. Dabei siehst du auch, was in keiner
Beschreibung steht: der Code des Ingest, die dbt-Modelle mit ihren Tests und die DAG. Die
schreiben weiterhin Menschen.

Nichts aus Lektion 1 bis 4 wird geändert. Alles entsteht in einem neuen Projekt
`daeng-KÜRZEL-l5-XXXX`, und am Ende baust du es wieder ab. Die Airflow-Umgebung kostet pro
Stunde, solange sie existiert. Plane die Lektion darum in einem Stück, mit Schritt 10 am
Schluss.

## Der Ablauf

Die Airflow-Umgebung braucht rund 25 Minuten, bis sie bereit ist. Du startest sie darum
zuerst, in einem zweiten Terminal, und baust in dieser Zeit mit Claude Code die Pipeline.

| Schritt | Du, im zweiten Terminal | Airflow-Umgebung | Claude Code |
|---|---|---|---|
| 1 | `infra/basis` planen und anwenden | | Projekt anlegen |
| 2 | | entsteht | die Beschreibung lesen |
| 3 | | entsteht | Images bauen |
| 4 | | entsteht | `infra/pipeline` planen |
| 5 | | entsteht | `infra/pipeline` anwenden |
| 6 | | bereit | DAG ausrollen, erster Lauf |
| 7 | | läuft | Ergebnis vergleichen |
| 8 | | läuft | eine Einstellung ändern |
| 9 | den Job von Hand ändern, als Kollege | läuft | Abweichung finden und beheben |
| 10 | `destroy` für `pipeline`, dann für `basis` | wird gelöscht | prüfen, was übrig ist |
| 11 | | | Rückblick |

## Die Karte

```mermaid
flowchart LR
  subgraph R["Repo: lesen, anwenden"]
    B["infra/basis/<br/>17 Ressourcen · Schritt 1"]
    P["infra/pipeline/<br/>17 Ressourcen · Schritt 2, 4, 5, 8, 9"]
    S["ingest/, referenz/transform/<br/>Quellcode · Schritt 3"]
    D["dags/gtfs_pipeline.py<br/>Schritt 6"]
  end
  subgraph L["Dein Rechner"]
    TF["Terraform<br/>State: zwei Dateien terraform.tfstate"]
  end
  subgraph G["Projekt daeng-KÜRZEL-l5-XXXX"]
    AF["Managed Airflow daeng-airflow<br/>DAG gtfs_pipeline · Schritt 1, 6"]
    AR["Artifact Registry daeng<br/>ingest:v1, transform:v1 · Schritt 3"]
    J["Cloud-Run-Jobs ingest-gtfs,<br/>transform-gtfs · Schritt 5"]
    BQ["BigQuery: raw, staging,<br/>intermediate, marts · Schritt 5, 7"]
  end
  B -- plan, apply --> TF
  P -- plan, apply --> TF
  TF -- legt an --> AF
  TF -- legt an --> AR
  TF -- legt an --> J
  TF -- legt Datasets an --> BQ
  S -- Cloud Build --> AR
  AR -. Image .-> J
  D -- hochladen --> AF
  AF -- startet --> J
  J -- schreiben Tabellen --> BQ
```

## Bevor es losgeht

Voraussetzung ist die [Vorbereitung](VORBEREITUNG.md): Claude Code, gcloud und ein
Rechnungskonto mit Education-Guthaben. Die Pipeline entsteht in einem neuen Projekt. Dein
Projekt aus Lektion 1 und 2 brauchst du nur in Schritt 7, für den Vergleich.

Die Befehle in diesem Abschnitt tippst du selbst. Claude Code startest du mit dem letzten.

Neu ist Terraform. Auf macOS:

```bash
brew tap hashicorp/tap
brew install hashicorp/tap/terraform
terraform version
```

Für Windows und Linux steht der Weg auf der Seite
[Install Terraform](https://developer.hashicorp.com/terraform/install). Die Lektion braucht
Version 1.9 oder neuer. Der Testlauf lief mit `Terraform v1.17.2`.

Im Terminal, im Ordner `daeng-hs26-gcp`:

```bash
git pull
gcloud auth login
gcloud auth application-default login
gcloud config get-value project
git status --short ingest dags infra
claude
```

`gcloud config get-value project` zeigt dein Projekt aus Lektion 1, und `git status` gibt
nichts aus. Erst dann startest du Claude Code.

Öffne danach ein zweites Terminal im selben Ordner. Ab jetzt gibt es zwei Arten von
Befehlen, und jeder Codeblock sagt mit seinem Titel, zu welcher er gehört.

| Titel über dem Codeblock | Wer führt die Befehle aus | Wo | Was du tust |
|---|---|---|---|
| **Befehle** | Claude Code, nach deinem Prompt | im ersten Terminal, in Claude Code | Du tippst nichts. Du vergleichst, was Claude Code vorschlägt, mit der Liste und gibst frei. |
| **Selbst tippen** | du | im zweiten Terminal | Du tippst oder kopierst die Befehle. Claude Code führt sie nicht aus, und kein Prompt verlangt sie. |

Eine Ausnahme steht jeweils unter **Darf abweichen**: Sperrt der Auto-Modus einen Befehl aus
**Befehle**, führst du ihn in Claude Code mit der `!`-Zeile aus, die es anbietet. Auch das
geschieht im ersten Terminal.

Heute tippst du an vier Stellen selbst:

| Schritt | Selbst tippen | Warum nicht Claude Code |
|---|---|---|
| 1 | `terraform plan` und `terraform apply` für `infra/basis` | Der zweite Befehl läuft rund 25 Minuten und würde Claude Code so lange belegen. |
| 9 | `gcloud run jobs update` | Du spielst einen Kollegen, der an der Beschreibung vorbei ändert. Claude Code darf das laut `CLAUDE.md` nicht. |
| 10 | zweimal `terraform destroy` | Löschen ist in diesem Kurs deine Aufgabe. |
| 10 | `git checkout` und `gcloud config set project` | Aufräumen auf deinem Rechner, nach dem Abbau |

Lass das zweite Terminal in Schritt 1 offen und den Rechner wach, bis der Befehl dort fertig
ist.

Das Repo hat neue Dateien (`infra/basis/`, `infra/pipeline/`, `dags/gtfs_pipeline.py`) und
neue Zeilen in `CLAUDE.md`, `.claude/settings.json` und `.gitignore`. Lief Claude Code schon
vor dem `git pull`, startest du es neu, damit es die neuen Regeln liest.

| Neue Regel für Claude Code | Grund |
|---|---|
| arbeitet mit `infra/` nur in einem Projekt, dessen ID `-l5-` enthält | Dein Projekt aus Lektion 1 bis 4 bleibt unberührt. |
| wendet nur eine gespeicherte Plan-Datei an, deren Plan du gesehen hast | Angewendet wird, was du gelesen hast. |
| wendet keinen Plan an, der etwas zerstört, und führt nie `terraform destroy` aus | Löschen ist in diesem Kurs deine Aufgabe. |
| ändert nichts mit `gcloud` oder `bq`, was in `infra/` beschrieben ist | Sonst weicht das Projekt von der Beschreibung ab. |

Was die Airflow-Umgebung kostet, steht im roten Kasten ganz oben. Für die Lektion reicht
dein Guthaben gut. Das Budget `daeng-budget` aus der Vorbereitung gilt für das ganze
Rechnungskonto und damit auch für das neue Projekt.

### So ist jeder Schritt aufgebaut

| Block | Was er dir sagt |
|---|---|
| **In diesem Schritt** | das Ziel, was du tust, und ob du warten musst |
| **Ausgangslage** | was im Betrieb passiert ist, falls der Schritt etwas nachstellt |
| **Prompt** | was du in Claude Code einfügst |
| **Befehle** | was Claude Code auf den Prompt hin ausführt. Die Liste ist zum Vergleichen da, du tippst sie nicht. |
| **Selbst tippen** | was du selbst im zweiten Terminal eintippst. Claude Code führt diese Befehle nicht aus. |
| **Im Output von Claude Code** | was vorkommen muss, was abweichen darf, und wann du stoppst |
| **Selbst prüfen** | was du mit eigenen Augen siehst, bevor du weitergehst |
| **Einordnung** | was der Schritt zeigt |

Alle Terraform-Befehle beginnen mit `terraform -chdir=infra/ORDNER`. So bleibst du im Ordner
`daeng-hs26-gcp`, und Terraform arbeitet im genannten Ordner.

---

## 1. Das Projekt anlegen und Airflow starten

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** Ein zweites Projekt existiert, und die Airflow-Umgebung entsteht darin.
> - **Du machst:** das Projekt von Claude Code anlegen lassen, dann im zweiten Terminal
>   selbst planen und anwenden.
> - **Wartezeit:** Die Umgebung braucht rund 25 Minuten. Du wartest nicht darauf und machst
>   mit Schritt 2 weiter.

Terraform braucht ein Projekt, in dem es arbeiten kann, und zwei APIs, über die es alle
weiteren einschaltet. Diesen Anfang macht `gcloud`, wie in der Vorbereitung. Alles danach
steht in `infra/`.

Ersetze `KÜRZEL` im Prompt durch dein ZHAW-Kürzel in Kleinbuchstaben.

**Prompt**

```text
Lektion 5 arbeitet in einem zweiten Projekt. Lies zuerst den Abschnitt "Lektion 5" in
CLAUDE.md. Mein Kürzel: KÜRZEL

1. Zeige mir das aktive Projekt und sein Rechnungskonto. Das Konto muss "Education" im Namen
   haben, sonst stoppe.
2. Lege ein neues Projekt mit der ID daeng-KÜRZEL-l5-XXXX an, wobei XXXX vier zufällige
   Kleinbuchstaben oder Ziffern sind, und verknüpfe es mit demselben Rechnungskonto.
3. Setze das neue Projekt als Standardprojekt von gcloud. Das Quota-Projekt der Application
   Default Credentials änderst du nicht.
4. Aktiviere im neuen Projekt nur die APIs cloudresourcemanager und serviceusage. Alle
   anderen APIs schaltet Terraform ein.
5. Lege in infra/basis und in infra/pipeline je eine Datei terraform.tfvars an, mit einer
   Zeile: project_id ist die ID des neuen Projekts.
6. Führe in beiden Ordnern terraform init und danach terraform validate aus. Kein plan, kein
   apply.
7. Zeige mir zum Schluss die neue Projekt-ID, das Rechnungskonto und das Ergebnis von
   validate für beide Ordner.
```

**Befehle**

```bash
gcloud config get-value project
gcloud billing projects describe daeng-KÜRZEL-XXXX
gcloud billing accounts list

gcloud projects create daeng-KÜRZEL-l5-XXXX --name="DAENG Lektion 5"
gcloud billing projects link daeng-KÜRZEL-l5-XXXX --billing-account=XXXXXX-XXXXXX-XXXXXX
gcloud config set project daeng-KÜRZEL-l5-XXXX
gcloud services enable cloudresourcemanager.googleapis.com serviceusage.googleapis.com

# infra/basis/terraform.tfvars und infra/pipeline/terraform.tfvars, je eine Zeile:
# project_id = "daeng-KÜRZEL-l5-XXXX"

terraform -chdir=infra/basis init
terraform -chdir=infra/pipeline init
terraform -chdir=infra/basis validate
terraform -chdir=infra/pipeline validate
```

**Im Output von Claude Code**

- **Muss vorkommen:** `billingEnabled: true` für das neue Projekt, zweimal
  `Terraform has been successfully initialized!` und zweimal
  `Success! The configuration is valid.`
- **Darf abweichen:** Claude Code stoppt beim Verknüpfen mit dem Rechnungskonto, wie in der
  Vorbereitung. Dann führst du den Befehl mit der `!`-Zeile aus, die Claude Code anbietet.
  Meldet `gcloud projects create`, die ID sei vergeben, nimmt Claude Code vier andere
  Zeichen. Bei `init` lädt Terraform den Provider für Google Cloud herunter, das dauert rund
  eine Minute.
- **Stopp, wenn:** ein Rechnungskonto ohne "Education" vorkommt, wenn `gcloud` mehr als die
  zwei APIs aktiviert, oder wenn Claude Code `terraform plan` oder `terraform apply` in
  `infra/basis` ausführt. Diesen Teil machst du selbst.

**Selbst tippen**

Im zweiten Terminal, im Ordner `daeng-hs26-gcp`. Claude Code führt diese zwei Befehle nicht
aus, weil der zweite rund 25 Minuten läuft. Lies nach dem ersten die letzten Zeilen, bevor
du den zweiten startest.

```bash
terraform -chdir=infra/basis plan -out=basis.tfplan
terraform -chdir=infra/basis apply basis.tfplan
```

Der Plan endet mit `Plan: 17 to add, 0 to change, 0 to destroy.` und mit dem Hinweis, wie
er angewendet wird. Der Hinweis nennt den Befehl ohne `-chdir`. Du brauchst die Form von
oben.

| Wann | Was passiert | Wo du es siehst |
|---|---|---|
| sofort | Terraform schaltet neun APIs ein, jede braucht gut eine Minute. | Zeilen mit `google_project_service.apis` |
| nach rund anderthalb Minuten | 60 Sekunden Pause. Daneben entstehen die Ablage `daeng`, zwei Buckets und `airflow-sa`. | `time_sleep.after_apis: Creating...` |
| nach rund zweieinhalb Minuten | Die Umgebung entsteht. | `google_composer_environment.airflow: Still creating... [00m10s elapsed]`, alle zehn Sekunden eine neue Zeile |
| nach rund 26 Minuten | Die Umgebung ist bereit. Im Testlauf brauchte sie 23 Minuten 47 Sekunden. | `Apply complete! Resources: 17 added, 0 changed, 0 destroyed.`, darunter `Outputs:` |

**Während du wartest:** Geh weiter zu Schritt 2. Bis Schritt 5 brauchst du das zweite
Terminal nicht.

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] [Console](https://console.cloud.google.com) → Projektauswahl oben links → Tab
>   **Alle**: Unterhalb der Organisation `zhaw.ch` steht `daeng-KÜRZEL-l5-XXXX`. Wähle es
>   für den Rest der Lektion aus.
> - [ ] Zweites Terminal: Der Plan endete mit `Plan: 17 to add, 0 to change, 0 to destroy.`
> - [ ] Zweites Terminal, nach rund drei Minuten: Die letzte Zeile beginnt mit
>   `google_composer_environment.airflow: Still creating...`
> - [ ] [Managed Airflow](https://console.cloud.google.com/composer/environments): Die
>   Umgebung `daeng-airflow` steht in der Liste und ist noch nicht bereit.

**Einordnung**

Projekt, Rechnungskonto und zwei APIs entstehen auch heute mit Befehlen. Jede Einrichtung
mit Terraform hat einen solchen Anfang von Hand. Ab hier legt kein `gcloud`-Befehl mehr
etwas an, mit zwei Ausnahmen: der Build der Images in Schritt 3 und der Upload der DAG in
Schritt 6.

<details>
<summary>Warum zwei Ordner und zwei Mal 17 Ressourcen?</summary>

`infra/basis` enthält, was zuerst da sein muss und lange braucht. `infra/pipeline` enthält
die Pipeline selbst und ist schnell angelegt. Jeder Ordner hat seinen eigenen State. In
dieser Datei hält Terraform fest, was es angelegt hat, siehe Schritt 5. So planst, änderst
und zerstörst du die Pipeline, ohne die Umgebung anzufassen, auf die du 25 Minuten gewartet
hast. Dass beide Ordner 17 Ressourcen haben, ist Zufall.

</details>

<details>
<summary>Warum steht die Projekt-ID in einer Datei, die nicht im Repo liegt?</summary>

Die Beschreibung ist für alle gleich, die Projekt-ID nicht. `terraform.tfvars` enthält die
Werte, die nur für dich gelten, und steht darum in `.gitignore`. Terraform liest die Datei
bei jedem Befehl von selbst. Steht darin eine ID ohne `-l5-`, bricht jeder Plan ab.

</details>

---

## 2. Die Beschreibung lesen

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** Du weisst, was in `infra/` beschrieben ist und was nicht.
> - **Du machst:** Claude Code sechs Fragen zu den Dateien stellen und zwei Stellen selbst
>   nachlesen.

Die Beschreibung besteht aus wenigen Dateien pro Ordner. Terraform nennt sie Konfiguration
(englisch configuration), der Text hier sagt Beschreibung. Wie Terraform arbeitet, zeigt der
[Exkurs: Terraform](EXKURS-TERRAFORM.md) an einem einzelnen Bucket.

| Datei | Inhalt |
|---|---|
| `versions.tf` | welche Version von Terraform und welcher Provider gebraucht werden, und in welchem Projekt gearbeitet wird |
| `variables.tf` | Werte, die von aussen kommen: `project_id`, `region`, in `basis` die Version von Airflow, in `pipeline` der Image-Tag |
| `main.tf` | die Ressourcen |
| `outputs.tf` (nur `basis`) | Werte, die Terraform nach dem Anwenden ausgibt, zum Beispiel die Adresse der Airflow-Oberfläche |
| `.terraform.lock.hcl` | die genaue Version des Providers, damit alle dieselbe benutzen |
| `terraform.tfvars` | deine Projekt-ID, nicht im Repo |

Eine Ressource ist ein Block. Dieser hier steht gekürzt in `infra/pipeline/main.tf`:

```hcl
resource "google_bigquery_dataset" "ds" {
  for_each                   = toset(local.datasets)
  dataset_id                 = each.value
  location                   = var.region
  delete_contents_on_destroy = true
}
```

| Teil | Bedeutung |
|---|---|
| `"google_bigquery_dataset"` | die Art der Ressource. Der Provider kennt sie und weiss, wie man sie anlegt, ändert und löscht. |
| `"ds"` | der Name des Blocks innerhalb der Beschreibung |
| `for_each` | Aus einem Block entstehen mehrere Ressourcen, hier vier Datasets. |
| `delete_contents_on_destroy` | Das Dataset darf mit Inhalt zerstört werden. |

**Prompt**

```text
Lies infra/basis und infra/pipeline, ohne etwas zu ändern oder auszuführen, und beantworte
sechs Fragen, jede in höchstens drei Sätzen und mit Datei und Zeile:
1. Wie viele resource-Blöcke hat infra/pipeline/main.tf? Wie viele Ressourcen entstehen
   daraus? Woher kommt der Unterschied?
2. Woher weiss ein Job, welches Image er benutzt? Was weiss Terraform über den Inhalt dieses
   Images?
3. Was legt Terraform in BigQuery an? Was legt es dort nicht an?
4. Welche drei Zeilen sorgen dafür, dass am Ende alles zerstört werden kann? Was wäre ohne
   sie?
5. Welche Rollen hat airflow-sa? In welchem der zwei Ordner werden sie vergeben?
6. Was passiert, wenn in terraform.tfvars die ID meines Projekts aus Lektion 1 steht?
```

**Im Output von Claude Code**

| Frage | Erwartete Antwort |
|---|---|
| 1 | 11 Blöcke, 17 Ressourcen. `for_each` macht aus einem Block mehrere: vier Datasets, je zwei Rollen für `ingest-sa` und `transform-sa`, zwei Rechte für Airflow. |
| 2 | Aus der Zeile `image` im Block des Jobs: Ablage, Name und Image-Tag. Der Image-Tag kommt aus der Variable `image_tag` und ist `v1`. Terraform kennt nur diese Adresse und nicht den Inhalt des Images. |
| 3 | Die vier Datasets. Keine Tabelle. Die Tabellen legen der Ingest-Job und dbt an. |
| 4 | `force_destroy = true` am Bucket, `delete_contents_on_destroy = true` an den Datasets, `deletion_protection = false` an den Jobs. Ohne sie bricht ein `destroy` ab, sobald ein Bucket oder ein Dataset Inhalt hat, und die Jobs lassen sich gar nicht zerstören. |
| 5 | `roles/composer.worker` auf dem Projekt, vergeben in `infra/basis`. `roles/run.invoker` auf jedem der zwei Jobs und `roles/run.viewer` auf dem Projekt, vergeben in `infra/pipeline`. |
| 6 | Jeder Plan bricht ab mit `project_id muss -l5- enthalten (Schutz gegen falsches Projekt).` |

- **Stopp, wenn:** Claude Code eine Datei in `infra/` ändert oder einen Terraform-Befehl
  ausführt. Dieser Schritt liest nur.

**Was die Beschreibung enthält**

| Was | Wer legt es an | Wo es steht |
|---|---|---|
| Projekt, Verknüpfung mit dem Rechnungskonto | `gcloud`, Schritt 1 | in keiner Datei |
| APIs, Ablage für Images, zwei Buckets, Airflow-Umgebung | Terraform | `infra/basis/main.tf` |
| Bucket, Datasets, Service-Accounts, Rollen, Jobs | Terraform | `infra/pipeline/main.tf` |
| Images | Cloud Build, Schritt 3 | `ingest/Dockerfile`, `referenz/transform/Dockerfile` |
| Tabellen in `raw` | der Job `ingest-gtfs` | `ingest/main.py` |
| Tabellen in `staging`, `intermediate` und `marts`, mit ihren Tests | dbt im Job `transform-gtfs` | die Modelle in `referenz/transform/` |
| Reihenfolge und Zeitplan | Airflow, Schritt 6 | `dags/gtfs_pipeline.py` |

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] Öffne `infra/pipeline/main.tf` und such den Block `google_cloud_run_v2_job`
>   `transform`: `memory` ist `"1Gi"`, `timeout` ist `"1200s"`, `max_retries` ist `0`.
>   Dieselben Werte standen in Lektion 2 im Befehl `gcloud run jobs deploy`.
> - [ ] Öffne `infra/pipeline/variables.tf`: Die Variable `project_id` hat einen Block
>   `validation` mit `-l5-`.
> - [ ] Zweites Terminal: Die letzte Zeile beginnt weiterhin mit
>   `google_composer_environment.airflow: Still creating...`

**Einordnung**

Eine Beschreibung sagt, was sein soll. Ein Befehl sagt, was zu tun ist. In Lektion 2 stand
"1 GiB Speicher" in einem Prompt und danach in keiner Datei mehr. Heute steht
`memory = "1Gi"` in einer Datei, die im Repo liegt und die jede Änderung als Diff zeigt.

<details>
<summary>Terraform und OpenTofu</summary>

Terraform gehört seit 2025 IBM und steht seit August 2023 unter einer Lizenz, die den
Einsatz in Konkurrenzprodukten einschränkt. OpenTofu ist die offene Abspaltung unter dem
Dach der Linux Foundation. Es liest dieselben Dateien, der Befehl heisst `tofu` statt
`terraform`. Diese Lektion ist mit Terraform getestet. Benutze heute Terraform.

</details>

---

## 3. Die Images bauen

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** Zwei Images liegen in der Ablage `daeng` des neuen Projekts.
> - **Du machst:** zwei Builds mit Cloud Build starten lassen.
> - **Wartezeit:** rund eine halbe Minute für `ingest`, rund zwei Minuten für `transform`.

Im zweiten Terminal steht `google_composer_environment.airflow: Still creating...`. Damit
existieren die Ablage `daeng` in Artifact Registry (in der Console heisst sie Repository),
der Bucket für die Quell-Archive und die Rolle für den Build.

Das Image für `transform` entsteht aus `referenz/transform/`, dem dbt-Projekt auf dem Stand
von Lektion 2. Dein eigenes `transform/` enthält seit Lektion 3 auch die Modelle für die
Meldungen. Sie brauchen `raw.alerts` und die Verbindung `vertex-ai`, und beides gibt es im
neuen Projekt nicht.

**Prompt**

```text
Baue zwei Images mit Cloud Build in europe-west6 und lege sie in die Ablage daeng des neuen
Projekts, beide mit dem Image-Tag v1: ingest aus dem Ordner ingest/ und transform aus dem
Ordner referenz/transform/. Diesen Ordner als Quelle zu benutzen verlange ich ausdrücklich.
Die Quell-Archive gehen in den Bucket des neuen Projekts, der auf -build-staging endet, in
den Ordner source (--gcs-source-staging-dir). Benutze gcloud builds submit und nicht gcloud
run jobs deploy: Die Jobs legt Terraform in Schritt 5 an. Zeige mir für beide Builds ID,
Dauer und Status.
```

**Befehle**

```bash
gcloud builds submit ingest --region=europe-west6 \
  --tag=europe-west6-docker.pkg.dev/daeng-KÜRZEL-l5-XXXX/daeng/ingest:v1 \
  --gcs-source-staging-dir=gs://daeng-KÜRZEL-l5-XXXX-build-staging/source

gcloud builds submit referenz/transform --region=europe-west6 \
  --tag=europe-west6-docker.pkg.dev/daeng-KÜRZEL-l5-XXXX/daeng/transform:v1 \
  --gcs-source-staging-dir=gs://daeng-KÜRZEL-l5-XXXX-build-staging/source
```

**Im Output von Claude Code**

- **Muss vorkommen:** zwei Zeilen, die mit `Uploading tarball of` beginnen und den Bucket
  `daeng-KÜRZEL-l5-XXXX-build-staging` nennen, und für beide Builds der Status `SUCCESS`.
- **Darf abweichen:** die Dauer. Im Testlauf waren es 23 bis 28 Sekunden für `ingest` und
  1 Minute 52 Sekunden für `transform`. Scheitert der erste Build mit einem Fehler zu
  Berechtigungen, ist die Rolle für den Build noch nicht überall wirksam. Dann eine Minute
  warten und nochmals starten.
- **Stopp, wenn:** der Befehl `gcloud run jobs deploy` lautet, oder wenn die Zeile
  `Uploading tarball of` einen Bucket nennt, der auf `_cloudbuild` endet. Dann fehlt
  `--gcs-source-staging-dir`, und `gcloud` legt selbst einen Bucket in den USA an, den
  Terraform nicht kennt.

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] [Artifact Registry](https://console.cloud.google.com/artifacts) → `daeng`: zwei
>   Images, `ingest` und `transform`, beide mit dem Image-Tag `v1`.
> - [ ] [Cloud Build](https://console.cloud.google.com/cloud-build/builds) → Region
>   `europe-west6`: zwei Builds, beide grün.
> - [ ] [Cloud Run → Jobs](https://console.cloud.google.com/run/jobs): Die Liste ist leer.
>   Ein Build erzeugt ein Image und keinen Job.

**Einordnung**

In Lektion 1 hat `gcloud run jobs deploy --source` gebaut und deployt, in einem Befehl.
Heute sind es zwei Schritte. Cloud Build erzeugt ein Image mit einer Adresse, und die
Beschreibung nennt diese Adresse. Terraform sieht davon nur den Image-Tag. Baust du unter
`v1` ein zweites Mal, ändert sich das Image, aber kein Plan zeigt es. In einem Team ist der
Image-Tag darum die ID des Commits, aus dem das Image gebaut wurde. Dann ändert jeder Build
eine Zeile der Beschreibung.

---

## 4. Planen

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** Du hast gelesen, was Terraform anlegen wird, bevor etwas entsteht.
> - **Du machst:** einen Plan für `infra/pipeline` erzeugen und speichern lassen.

**Prompt**

```text
Erzeuge für infra/pipeline einen Plan und speichere ihn als pipeline.tfplan. Wende nichts
an. Zeige mir die Zeile mit der Summe, die Ressourcen nach Art gruppiert mit ihrer Anzahl,
und den Block des Jobs transform-gtfs aus dem Plan im Wortlaut.
```

**Befehle**

```bash
terraform -chdir=infra/pipeline plan -out=pipeline.tfplan
```

**So liest du einen Plan**

| Zeichen | Bedeutung |
|---|---|
| `+` | wird angelegt |
| `~` | wird geändert, die Ressource bleibt bestehen (`updated in-place`) |
| `-` | wird zerstört |
| `-/+` | wird zerstört und neu angelegt |
| `(known after apply)` | Diesen Wert vergibt Google Cloud erst beim Anlegen. |

**Im Output von Claude Code**

- **Muss vorkommen:** `Plan: 17 to add, 0 to change, 0 to destroy.` und
  `Saved the plan to: pipeline.tfplan`. Im Block des Jobs `transform-gtfs` stehen
  `+ image = "europe-west6-docker.pkg.dev/daeng-KÜRZEL-l5-XXXX/daeng/transform:v1"` und
  `+ "memory" = "1Gi"`.
- **Darf abweichen:** Claude Code zeigt den Block mit einem zweiten Befehl,
  `terraform -chdir=infra/pipeline show pipeline.tfplan`. Der Hinweis am Ende des Plans
  nennt `terraform apply "pipeline.tfplan"` ohne `-chdir`.
- **Stopp, wenn:** Claude Code den Plan gleich anwendet, oder wenn in der Summe bei
  `to change` oder `to destroy` etwas anderes als 0 steht. Im leeren Projekt gibt es nichts
  zu ändern und nichts zu zerstören.

Die 17 Ressourcen im Plan:

| Art | Anzahl | Was |
|---|---|---|
| `google_bigquery_dataset` | 4 | `raw`, `staging`, `intermediate`, `marts` |
| `google_cloud_run_v2_job` | 2 | `ingest-gtfs`, `transform-gtfs` |
| `google_cloud_run_v2_job_iam_member` | 2 | `airflow-sa` darf die zwei Jobs starten |
| `google_project_iam_member` | 5 | je zwei Rollen für `ingest-sa` und `transform-sa`, eine für `airflow-sa` |
| `google_service_account` | 2 | `ingest-sa`, `transform-sa` |
| `google_storage_bucket` | 1 | `daeng-KÜRZEL-l5-XXXX-raw` |
| `google_storage_bucket_iam_member` | 1 | `ingest-sa` darf in den Bucket schreiben |

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] [BigQuery](https://console.cloud.google.com/bigquery): Das neue Projekt hat kein
>   Dataset.
> - [ ] [Cloud Run → Jobs](https://console.cloud.google.com/run/jobs): Die Liste ist
>   weiterhin leer. Ein Plan ändert nichts.
> - [ ] Im Ordner `infra/pipeline` liegt die Datei `pipeline.tfplan`.

**Einordnung**

Ein Plan beantwortet eine Frage: Worin unterscheidet sich das Projekt von der Beschreibung?
In einem leeren Projekt ist die Antwort die ganze Beschreibung. Die Plan-Datei hält diese
Antwort fest. Beim Anwenden rechnet Terraform nicht neu, es führt genau diesen Plan aus. Hat
sich das Projekt seit dem Plan verändert, verweigert Terraform ihn mit
`Error: Saved plan is stale`. In einem Team liest eine zweite Person den Plan, bevor ihn
jemand anwendet.

---

## 5. Anwenden

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** Die 17 Ressourcen der Pipeline existieren.
> - **Du machst:** die Plan-Datei anwenden lassen und das Ergebnis in der Console ansehen.

**Prompt**

```text
Wende die Plan-Datei pipeline.tfplan an, genau diese und ohne neuen Plan. Zeige mir danach
die Liste der Ressourcen im State und für beide Jobs Image, Speicher, Timeout und
Service-Account.
```

**Befehle**

```bash
terraform -chdir=infra/pipeline apply pipeline.tfplan
terraform -chdir=infra/pipeline state list

gcloud run jobs describe ingest-gtfs --region=europe-west6
gcloud run jobs describe transform-gtfs --region=europe-west6
```

**Im Output von Claude Code**

- **Muss vorkommen:** `Apply complete! Resources: 17 added, 0 changed, 0 destroyed.`, eine
  Liste mit 17 Zeilen aus dem State, und bei beiden Jobs ein Image mit dem Image-Tag `v1`.
- **Darf abweichen:** Der Auto-Modus sperrt `terraform apply`. Dann führst du den Befehl mit
  der `!`-Zeile aus, die Claude Code anbietet. Meldet Terraform
  `Error: Saved plan is stale`, erzeugt Claude Code den Plan aus Schritt 4 nochmals.
- **Stopp, wenn:** der Befehl `-auto-approve` enthält, wenn `terraform apply` ohne
  Plan-Datei läuft, oder wenn Claude Code einen Job mit `gcloud run jobs execute` startet.
  Die Jobs startet Airflow in Schritt 6.

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] [Cloud Run → Jobs](https://console.cloud.google.com/run/jobs): `ingest-gtfs` und
>   `transform-gtfs`, beide ohne Execution.
> - [ ] [BigQuery](https://console.cloud.google.com/bigquery): vier Datasets, alle leer.
> - [ ] [IAM](https://console.cloud.google.com/iam-admin/iam): `ingest-sa` und
>   `transform-sa` haben je BigQuery Data Editor und BigQuery Job User. `airflow-sa` hat
>   zwei Rollen auf dem Projekt.
> - [ ] [Cloud Storage](https://console.cloud.google.com/storage/browser): drei Buckets,
>   mit den Endungen `-raw`, `-build-staging` und `-composer`.
> - [ ] Im Ordner `infra/pipeline` liegt die Datei `terraform.tfstate`.

**Einordnung**

Seit diesem Schritt gibt es dieselbe Pipeline an drei Orten, und Terraform vergleicht sie
bei jedem Plan.

| | Beschreibung | State | Projekt |
|---|---|---|---|
| Was es ist | die Dateien in `infra/` | die Datei `terraform.tfstate` | was in Google Cloud existiert |
| Was es festhält | was sein soll | was Terraform angelegt hat, mit allen IDs | was ist |
| Wer es ändert | du, im Repo | nur Terraform | Terraform und alle, die im Projekt Rechte haben |

Der State liegt heute auf deinem Rechner und steht in `.gitignore`. Geht er verloren, weiss
Terraform nicht mehr, was ihm gehört, und will alles ein zweites Mal anlegen. In einem Team
liegt der State darum in einem Bucket, mit einer Sperre, damit nie zwei Personen gleichzeitig
anwenden.

---

## 6. Die DAG ausrollen

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** Airflow kennt die Pipeline und hat sie einmal ausgeführt.
> - **Du machst:** die DAG lesen, sie hochladen lassen und den ersten Lauf in der
>   Airflow-Oberfläche verfolgen.
> - **Wartezeit:** rund drei Minuten, bis Airflow die DAG zeigt, dann rund vier Minuten für
>   den Lauf.

Im zweiten Terminal muss `Apply complete! Resources: 17 added, 0 changed, 0 destroyed.`
stehen, darunter `Outputs:` mit fünf Zeilen. Läuft dort noch `Still creating...`, liest du
in der Zwischenzeit die DAG. Was eine DAG ist, zeigt der [Exkurs: Airflow](EXKURS-AIRFLOW.md)
an einer Pipeline mit zwei Tasks.

**Die DAG lesen**

| Zeile in `dags/gtfs_pipeline.py` | Bedeutung | In Lektion 2 |
|---|---|---|
| `schedule="30 11 * * 1,4"` und `tz="Europe/Zurich"` | Montag und Donnerstag um 11:30 | der Scheduler-Job `gtfs-pipeline-schedule` |
| `CloudRunExecuteJobOperator(... job_name="ingest-gtfs" ...)` | ein Task: startet den Job, wartet auf die Execution und scheitert, wenn sie scheitert | der Schritt `run_ingest` im Workflow |
| `ingest >> transform` | die Reihenfolge der Tasks | die Reihenfolge der Schritte in `pipeline/workflow.yaml` |
| `default_args={"retries": 0}` | Ein gescheiterter Task wird nicht wiederholt. | "Keine Wiederholungen" im Workflow |
| `catchup=False` | Airflow holt nicht alle Termine seit `start_date` nach. | |
| `os.environ["GCP_PROJECT"]` | In der Datei steht keine Projekt-ID. | `sys.get_env("GOOGLE_CLOUD_PROJECT_ID")` im Workflow |

**Prompt**

```text
Lade dags/gtfs_pipeline.py in die Airflow-Umgebung daeng-airflow in europe-west6. Prüfe
danach, ob Airflow beim Einlesen einen Fehler meldet, und wiederhole die Liste der DAGs, bis
gtfs_pipeline darin steht. Das dauert rund drei Minuten. Löse keinen Lauf aus: Airflow
startet von selbst einen Lauf für den letzten verpassten Termin. Zeige mir die Läufe von
gtfs_pipeline und warte, bis der erste fertig ist.
```

**Befehle**

```bash
gcloud composer environments storage dags import --environment=daeng-airflow \
  --location=europe-west6 --source=dags/gtfs_pipeline.py

gcloud composer environments run daeng-airflow --location=europe-west6 \
  dags list-import-errors

gcloud composer environments run daeng-airflow --location=europe-west6 dags list

gcloud composer environments run daeng-airflow --location=europe-west6 \
  dags list-runs -- gtfs_pipeline
```

**Während du wartest:** Öffne die Airflow-Oberfläche. Die Adresse steht im zweiten Terminal
unter `Outputs:` in der Zeile `airflow_uri`. Du meldest dich mit deinem ZHAW-Konto an. Sobald
`gtfs_pipeline` in der Liste steht, öffnest du die DAG und siehst dem Lauf zu: zuerst
`ingest`, dann `transform`.

**Im Output von Claude Code**

- **Muss vorkommen:** `No data found` nach `dags list-import-errors`, in der Liste der DAGs
  eine Zeile mit `gtfs_pipeline` und `/home/airflow/gcs/dags/gtfs_pipeline.py`, und ein Lauf,
  dessen ID mit `scheduled__` beginnt und der mit `success` endet.
- **Darf abweichen:** Die DAG steht erst nach rund drei Minuten in der Liste, Claude Code
  fragt bis dahin mehrmals nach. Der Lauf dauerte im Testlauf 3 Minuten 48 Sekunden. Das
  Datum in der ID des Laufs ist der letzte Montag oder Donnerstag, in UTC.
- **Stopp, wenn:** Claude Code `dags trigger` ausführt. Dann gibt es zwei Läufe, und der
  zweite wartet, bis der erste fertig ist.

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] Airflow-Oberfläche → `gtfs_pipeline`: ein Lauf, die Tasks `ingest` und `transform`
>   sind beide `success`.
> - [ ] [Cloud Run → Jobs](https://console.cloud.google.com/run/jobs): Beide Jobs haben
>   eine Execution, grün. "Ausgeführt von" ist `airflow-sa` und nicht dein Konto.
> - [ ] [BigQuery](https://console.cloud.google.com/bigquery) → `marts`: Die Tabelle
>   `trips_per_route_day` existiert.
> - [ ] [Cloud Storage](https://console.cloud.google.com/storage/browser) →
>   `daeng-KÜRZEL-l5-XXXX-composer` → `dags`: Dort liegt `gtfs_pipeline.py`.

**Einordnung**

Eine DAG ausrollen heisst, eine Datei in einen Bucket kopieren. Airflow liest den Ordner
regelmässig und übernimmt, was es findet. Die DAG steht darum nicht in `infra/`: Sie ändert
sich öfter als die Infrastruktur, und ein Upload braucht keinen Plan.

| | Workflows und Scheduler (Lektion 2) | Airflow (heute) |
|---|---|---|
| Die Pipeline ist | `pipeline/workflow.yaml`, YAML | `dags/gtfs_pipeline.py`, Python |
| Der Zeitplan ist | ein eigener Scheduler-Job | die Zeile `schedule` in derselben Datei |
| Qualitätsschranke | der Dataplex-Scan zwischen Ingest und Transform | die dbt-Tests im Job `transform-gtfs` |
| Kosten ohne Lauf | keine | die Umgebung, pro Stunde |
| Läuft auf | Google Cloud | jeder Cloud und dem eigenen Rechner |
| Oberfläche | die Console, eine Execution nach der anderen | alle DAGs, Läufe, Tasks und Logs an einem Ort |

<details>
<summary>Warum startet ein Lauf, obwohl <code>catchup=False</code> gesetzt ist?</summary>

`catchup=False` verhindert, dass Airflow jeden Termin seit `start_date` nachholt. Den
letzten verpassten Termin führt Airflow trotzdem einmal aus, sobald die DAG zum ersten Mal
erscheint. Managed Airflow legt neue DAGs zudem aktiv an und nicht pausiert. Darum läuft die
Pipeline wenige Minuten nach dem Upload, ohne dass jemand sie startet.

</details>

---

## 7. Das Ergebnis vergleichen

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** Du weisst, dass die neue Pipeline dasselbe Ergebnis liefert wie die aus
>   Lektion 1 und 2.
> - **Du machst:** dieselbe Abfrage in beiden Projekten ausführen lassen.

Ersetze `daeng-KÜRZEL-XXXX` im Prompt durch die ID deines Projekts aus Lektion 1.

**Prompt**

```text
Führe dieselbe Abfrage in zwei Projekten aus, im neuen Projekt und in meinem Projekt aus
Lektion 1 und 2 (daeng-KÜRZEL-XXXX): aus marts.trips_per_route_day pro feed_version die
Anzahl Zeilen, die Summe von n_trips, das früheste und das späteste service_date. Stelle die
zwei Ergebnisse nebeneinander. Ändere in keinem der zwei Projekte etwas.
```

**Befehle**

```bash
bq query --project_id=daeng-KÜRZEL-l5-XXXX --use_legacy_sql=false \
  "SELECT feed_version, COUNT(*) AS n_rows, SUM(n_trips) AS sum_trips,
          MIN(service_date) AS first_day, MAX(service_date) AS last_day
   FROM marts.trips_per_route_day GROUP BY feed_version"

bq query --project_id=daeng-KÜRZEL-XXXX --use_legacy_sql=false \
  "SELECT feed_version, COUNT(*) AS n_rows, SUM(n_trips) AS sum_trips,
          MIN(service_date) AS first_day, MAX(service_date) AS last_day
   FROM marts.trips_per_route_day GROUP BY feed_version"
```

**Im Output von Claude Code**

| Spalte | Erwarteter Wert | Im Testlauf vom 29.11.2026 |
|---|---|---|
| `feed_version` | in beiden Projekten dieselbe | 2026-11-25 |
| `n_rows` | in beiden Projekten gleich | 369 |
| `sum_trips` | in beiden Projekten gleich | 59111 |
| `first_day`, `last_day` | in beiden Projekten gleich, 14 Tage | 2026-11-25 bis 2026-12-08 |

- **Darf abweichen:** Die `feed_version` ist verschieden. Dann hat dein altes Projekt die
  neueste Version noch nicht geladen, weil seine Pipeline nur am Montag und am Donnerstag
  läuft. Vergleiche nach ihrer nächsten Execution nochmals. Ist die Version gleich und sind die
  Zahlen verschieden, rechnet dein dbt-Projekt aus Lektion 2 anders als die Musterlösung.
  `diff -r referenz/transform transform` zeigt, wo.
- **Stopp, wenn:** ein Befehl in einem der zwei Projekte etwas ändert.

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] [BigQuery](https://console.cloud.google.com/bigquery) → `marts` →
>   `trips_per_route_day` → Tab **Details**: Notiere die Anzahl Zeilen im neuen Projekt.
> - [ ] Wechsle in der Projektauswahl zu `daeng-KÜRZEL-XXXX` und öffne dieselbe Tabelle:
>   dieselbe Anzahl Zeilen. Wechsle danach zurück zum neuen Projekt.

**Einordnung**

Zwei Projekte liefern dasselbe Ergebnis und sind auf zwei Wegen entstanden. Das alte ist das
Ergebnis der Befehle aus zwei Lektionen. Das neue entstand aus 34 beschriebenen Ressourcen,
zwei Images und einer DAG, und es lässt sich auf demselben Weg jederzeit nochmals bauen. Was
die Pipeline rechnet, steht in beiden Fällen im Code: in `ingest/main.py` und in den
dbt-Modellen. Die Beschreibung hat davon keine Zeile erzeugt.

---

## 8. Eine Einstellung ändern

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** Der Job `transform-gtfs` hat 2 GiB Speicher, und die Beschreibung sagt
>   dasselbe.
> - **Du machst:** die Beschreibung ändern lassen, den Plan lesen, anwenden lassen.

**Ausgangslage**

Der Fahrplan wächst, und dbt kommt mit 1 GiB an seine Grenze. Der Job soll 2 GiB bekommen.
In Lektion 2 wäre das ein Befehl gewesen, `gcloud run jobs update` mit `--memory=2Gi`. Heute
änderst du die Beschreibung, und Terraform ändert den Job.

**Prompt 1: ändern und planen**

```text
Der Job transform-gtfs soll 2 GiB Speicher bekommen statt 1 GiB. Ändere dafür nur die
Beschreibung in infra/pipeline, genau eine Zeile, und zeige mir den Diff. Erzeuge dann einen
Plan, speichere ihn als change.tfplan und zeige mir die Zeile mit der Summe und die
geänderte Zeile aus dem Plan. Wende noch nichts an.
```

**Befehle**

```bash
git diff infra/pipeline/main.tf
terraform -chdir=infra/pipeline plan -out=change.tfplan
```

**Im Output von Claude Code**

- **Muss vorkommen:** ein Diff mit einer geänderten Zeile, im Plan
  `# google_cloud_run_v2_job.transform will be updated in-place` und
  `~ "memory" = "1Gi" -> "2Gi"`, und die Summe `Plan: 0 to add, 1 to change, 0 to destroy.`
- **Stopp, wenn:** Claude Code den Job mit `gcloud run jobs update` ändert, wenn der Plan
  mehr als eine Ressource nennt, oder wenn dort `must be replaced` steht.

**Prompt 2: anwenden**

```text
Wende change.tfplan an. Erzeuge danach noch einmal einen Plan, ohne ihn zu speichern.
```

**Befehle**

```bash
terraform -chdir=infra/pipeline apply change.tfplan
terraform -chdir=infra/pipeline plan
```

**Im Output von Claude Code**

- **Muss vorkommen:** `google_cloud_run_v2_job.transform: Modifications complete after`,
  im Testlauf nach 11 Sekunden, dann
  `Apply complete! Resources: 0 added, 1 changed, 0 destroyed.` und nach dem zweiten Plan
  `No changes. Your infrastructure matches the configuration.`
- **Stopp, wenn:** der zweite Plan etwas anderes meldet als `No changes`.

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] [Cloud Run → Jobs](https://console.cloud.google.com/run/jobs) → `transform-gtfs`:
>   Der Job hat 2 GiB Speicher.
> - [ ] Zweites Terminal: `git diff infra/pipeline/main.tf` zeigt eine geänderte Zeile, mit
>   `"1Gi"` in Rot und `"2Gi"` in Grün.

**Einordnung**

Die Änderung steht jetzt an drei Orten, die übereinstimmen: in der Datei, im State und im
Projekt. `No changes` ist der Ruhezustand. Der Diff in Git zeigt später, wer den Speicher
wann erhöht hat, sobald die Änderung in einem Commit liegt. Nach einem Befehl wie in
Lektion 2 stünde das nur im Verlauf eines Terminals.

---

## 9. Eine Abweichung finden

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** Du hast gesehen, wie Terraform eine Änderung findet, die jemand an der
>   Beschreibung vorbei gemacht hat.
> - **Du machst:** als Kollege den Speicher von Hand ändern, dann planen und anwenden
>   lassen.

**Ausgangslage**

Ein Kollege sieht in der Console, dass `transform-gtfs` 2 GiB Speicher hat. Eine Execution
dauert keine Minute, also hält er 1 GiB für genug und stellt den Job zurück. Die
Beschreibung in `infra/` kennt er nicht. Am Job selbst ist nicht zu sehen, dass er zu einer
Beschreibung gehört.

**Selbst tippen**

Im zweiten Terminal. Du spielst den Kollegen. Claude Code führt diesen Befehl nicht aus,
weil es laut `CLAUDE.md` nichts an der Beschreibung vorbei ändert.

```bash
gcloud run jobs update transform-gtfs --region=europe-west6 --memory=1Gi
```

**Prompt 1: finden**

```text
Jemand hat im Projekt etwas von Hand geändert. Finde mit einem Plan für infra/pipeline
heraus, was von der Beschreibung abweicht, und speichere ihn als drift.tfplan. Wende nichts
an und ändere keine Datei. Sag mir, welche Ressource und welches Feld betroffen sind.
```

**Befehle**

```bash
terraform -chdir=infra/pipeline plan -out=drift.tfplan
```

**Im Output von Claude Code**

- **Muss vorkommen:** `# google_cloud_run_v2_job.transform will be updated in-place`,
  `~ "memory" = "1Gi" -> "2Gi"` und `Plan: 0 to add, 1 to change, 0 to destroy.`
- **Darf abweichen:** Der Plan meldet `No changes`. Dann hat der Befehl, den du selbst
  getippt hast, das falsche Projekt getroffen. `gcloud config get-value project` muss das
  neue Projekt zeigen.
- **Stopp, wenn:** Claude Code den Plan gleich anwendet oder `main.tf` an den Wert im
  Projekt anpasst. Was gilt, entscheidest du.

Eine Abweichung (englisch Drift) lässt sich in zwei Richtungen auflösen:

| Entscheidung | Was du tust | Ergebnis |
|---|---|---|
| Die Beschreibung gilt. | den Plan anwenden | Der Job hat wieder 2 GiB. |
| Der Kollege hat recht. | die Beschreibung auf 1 GiB ändern | Der nächste Plan meldet `No changes`. |

Heute gilt die Beschreibung, denn die 2 GiB aus Schritt 8 hatten einen Grund.

**Prompt 2: beheben**

```text
Die Beschreibung gilt. Wende drift.tfplan an und erzeuge danach noch einmal einen Plan, ohne
ihn zu speichern.
```

**Befehle**

```bash
terraform -chdir=infra/pipeline apply drift.tfplan
terraform -chdir=infra/pipeline plan
```

**Im Output von Claude Code**

- **Muss vorkommen:** `google_cloud_run_v2_job.transform: Modifications complete after` und
  nach dem zweiten Plan `No changes. Your infrastructure matches the configuration.`
- **Stopp, wenn:** der zweite Plan etwas anderes meldet als `No changes`.

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] [Cloud Run → Jobs](https://console.cloud.google.com/run/jobs) → `transform-gtfs`:
>   Der Job hat wieder 2 GiB Speicher.
> - [ ] Vergleiche den Plan aus diesem Schritt mit dem aus Schritt 8: dieselbe Ressource,
>   dieselbe Zeile, dieselbe Summe.

**Einordnung**

Der Plan in diesem Schritt ist derselbe wie in Schritt 8. Dort hatte sich die Beschreibung
geändert, hier das Projekt. Terraform zeigt den Unterschied zwischen beiden. Es zeigt nicht,
wer ihn verursacht hat und ob er gewollt ist. Darum liest jemand jeden Plan, bevor er
angewendet wird. Ein Plan, der regelmässig läuft und nichts anwendet, ist zugleich eine
Kontrolle: Meldet er etwas anderes als `No changes`, hat jemand von Hand eingegriffen.

<details>
<summary>Was Terraform nicht als Abweichung zeigt</summary>

- **Was nicht in seinem State steht.** Legt jemand von Hand einen dritten Job an, kommt er
  in keinem Plan vor.
- **Felder, die die Beschreibung ausdrücklich ignoriert.** `gcloud` schreibt bei jeder
  Änderung seinen Namen und seine Version auf den Job (`client`, `client_version`). Im
  ersten Testlauf zeigte der Plan darum drei Felder statt eines. Seither steht bei beiden
  Jobs `ignore_changes = [client, client_version]`.
- **Den Inhalt eines Images.** Terraform kennt nur den Image-Tag, siehe Schritt 3.

</details>

---

## 10. Abbauen

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** Das neue Projekt ist leer, nichts kostet mehr, und `gcloud` zeigt wieder auf
>   dein Projekt aus Lektion 1.
> - **Du machst:** zweimal `terraform destroy` selbst tippen, prüfen lassen, was übrig ist,
>   und zurück zum alten Projekt wechseln.
> - **Wartezeit:** Das Löschen der Umgebung dauert rund acht Minuten.

Willst du Übung 1 oder Übung 2 machen, dann jetzt, vor diesem Schritt. Beide brauchen das
aufgebaute Projekt.

> [!CAUTION]
> **Hier baust du ab.** Ohne diesen Schritt kostet die Airflow-Umgebung weiter, auch wenn du
> die Lektion vorher abgebrochen hast. Die zwei Befehle zerstören alles, was Terraform im
> neuen Projekt angelegt hat, mit Inhalt: Tabellen, Dateien in den Buckets, Images. Du liest
> vor jedem `yes` die Summe und die Projekt-ID. Fertig bist du erst, wenn im zweiten Terminal
> zweimal `Destroy complete!` steht.

**Selbst tippen**

Im zweiten Terminal. Claude Code führt `terraform destroy` nie aus, auch nicht auf Verlangen.
Läuft dort noch der Befehl aus Schritt 1, wartest du, bis er fertig ist.

```bash
terraform -chdir=infra/pipeline destroy
terraform -chdir=infra/basis destroy
```

Jeder der zwei Befehle zeigt zuerst einen Plan. Er endet mit
`Plan: 0 to add, 0 to change, 17 to destroy.` und der Frage
`Do you really want to destroy all resources?`. Nur die Antwort `yes` zerstört. Die
Reihenfolge ist umgekehrt zum Aufbau: zuerst `pipeline`, weil ihre Jobs und Rechte auf die
Images und auf `airflow-sa` aus `basis` verweisen. Im Testlauf brauchte das Löschen der
Umgebung 8 Minuten 2 Sekunden.

**Während du wartest:** Lies Schritt 11.

**Prompt**

```text
Prüfe, nur lesend, was im neuen Projekt noch existiert: Airflow-Umgebungen in europe-west6,
Cloud-Run-Jobs, Datasets, Buckets, Ablagen in Artifact Registry und Service-Accounts. Gib
pro Punkt LEER aus oder die Liste. Lösche nichts.
```

**Befehle**

```bash
gcloud composer environments list --locations=europe-west6
gcloud run jobs list --region=europe-west6
bq ls
gcloud storage ls
gcloud artifacts repositories list --location=europe-west6
gcloud iam service-accounts list
```

**Im Output von Claude Code**

| Punkt | Erwartet | Im Testlauf vom 29.11.2026 |
|---|---|---|
| Airflow-Umgebungen, Jobs, Datasets, Ablagen | LEER | LEER |
| Buckets | LEER. Ein Bucket mit der Endung `_cloudbuild` steht nur da, wenn in Schritt 3 ein Build ohne `--gcs-source-staging-dir` lief. | ein Bucket `_cloudbuild`, weil der erste Build dort ohne die Option lief |
| Service-Accounts | nur das Compute-Standardkonto, `...-compute@developer.gserviceaccount.com` | nur das Compute-Standardkonto |

- **Stopp, wenn:** Claude Code etwas löschen will. Was übrig ist, löschst du in der Console.

**Selbst tippen**

Im zweiten Terminal, zum Schluss. Du nimmst die Änderung aus Schritt 8 zurück und stellst
`gcloud` wieder auf dein Projekt aus Lektion 1.

```bash
git checkout infra/pipeline/main.tf
git status

gcloud config set project daeng-KÜRZEL-XXXX
gcloud config get-value project
```

Das leere Projekt kostet nichts. Du kannst es stehen lassen. Die neun APIs bleiben
eingeschaltet, auch das kostet nichts.

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] Zweites Terminal: zweimal `Destroy complete! Resources: 17 destroyed.`
> - [ ] [Managed Airflow](https://console.cloud.google.com/composer/environments), im neuen
>   Projekt: keine Umgebung.
> - [ ] [Cloud Run → Jobs](https://console.cloud.google.com/run/jobs),
>   [BigQuery](https://console.cloud.google.com/bigquery) und
>   [Cloud Storage](https://console.cloud.google.com/storage/browser), im neuen Projekt:
>   keine Jobs, keine Datasets, keine Buckets.
> - [ ] `git status` zeigt keine geänderte Datei, und `gcloud config get-value project`
>   zeigt `daeng-KÜRZEL-XXXX`.
> - [ ] Am nächsten Tag:
>   [Abrechnung → Berichte](https://console.cloud.google.com/billing/reports), gruppiert
>   nach Projekt. Das neue Projekt hat Kosten nur am Tag der Lektion.

**Einordnung**

Ob etwas zerstört werden darf, steht in der Beschreibung, in den drei Zeilen aus Schritt 2.
In einem produktiven Projekt stünden sie anders, und ein `destroy` würde an den Datasets
scheitern, wie es dort sein soll. Was aus einer Beschreibung entstanden ist, lässt sich aus
ihr wieder aufbauen, mit den Schritten 1 bis 6. Für die Daten gilt das nicht: Die geladenen
Versionen in `raw` sind weg, und der Herausgeber liefert nur die aktuelle Version. Eine
Beschreibung baut Infrastruktur wieder auf und keine Daten.

---

## 11. Was jetzt läuft

Im neuen Projekt läuft nichts mehr. In deinem Projekt aus Lektion 1 bis 4 läuft alles wie
vor dieser Lektion: `gtfs-pipeline` am Montag und am Donnerstag, `alerts-pipeline` jeden
Tag, und der Agent, sobald `gtfs-pipeline` scheitert.

**Der Lebenszyklus**

| Phase | Womit | Wer | Schritt |
|---|---|---|---|
| beschreiben | Dateien in `infra/` | du, mit Claude Code | 2, 8 |
| planen | `terraform plan -out=...` | Claude Code | 4, 8, 9 |
| anwenden | `terraform apply` mit der Plan-Datei | Claude Code. Du in Schritt 1 und immer, wenn der Plan etwas zerstört. | 1, 5, 8, 9 |
| laufen lassen | die DAG nach Zeitplan | Airflow | 6 |
| ändern | eine Zeile, ein Plan, einmal anwenden | du, mit Claude Code | 8 |
| Abweichung finden | `terraform plan` | Claude Code | 9 |
| abbauen | `terraform destroy` | du | 10 |

**Zwei Wege zur selben Pipeline**

| | Lektion 1 und 2 | Lektion 5 |
|---|---|---|
| Die Infrastruktur entsteht | Prompt für Prompt, mit `gcloud`-Befehlen | aus der Beschreibung in `infra/`, mit zwei Mal `terraform apply` |
| Was existieren soll, steht | in keiner Datei | in Dateien im Repo |
| Ein zweites Projekt | die Befehle wiederholen, acht Prompts im Schnellstart | dieselben Dateien, eine andere `project_id` |
| Eine Änderung | ein Befehl | eine Zeile, ein Plan, einmal anwenden |
| Eine Änderung von Hand | fällt niemandem auf | steht im nächsten Plan |
| Abbauen | Ressource für Ressource, oder das Projekt löschen | `terraform destroy` |
| Orchestrierung | Workflows und Scheduler | Airflow |

**Was eine Beschreibung nicht leistet**

- **Sie schreibt keinen Code.** `ingest/main.py`, die dbt-Modelle, ihre Tests und die DAG
  hat jemand geschrieben, aus einer Spezifikation und mit Claude Code. Terraform legt den
  Rahmen an, in dem dieser Code läuft.
- **Sie kennt keine Daten.** Nach Schritt 10 sind die Tabellen weg, und kein Plan bringt sie
  zurück.
- **Sie baut nicht alles in einem Zug.** Der Dataplex-Scan aus Lektion 1 fehlt heute. Ein
  Scan lässt sich erst anlegen, wenn seine Tabelle existiert, und `raw.trips` entsteht bei
  der ersten Execution von `ingest-gtfs`. Im Testlauf endete der Versuch mit
  `Error 400: The source BigQuery table of the data scan is not found`. Auch mit Terraform
  bleibt eine Reihenfolge: Infrastruktur, erster Lauf, Prüfungen.
- **Sie sieht nur, was in ihrem State steht.** Was jemand daneben von Hand anlegt, kommt in
  keinem Plan vor.

**Was heute nicht vorkam**

- **Der State im Team.** Er liegt dann in einem Bucket, mit einer Sperre gegen
  gleichzeitiges Anwenden.
- **Git als Weg jeder Änderung.** Ein Branch, ein Pull Request mit dem Plan als Anhang, eine
  zweite Person, die ihn liest, und ein Automat, der nach dem Merge anwendet.
- **Test und Produktion.** Beide entstehen aus denselben Dateien, mit verschiedenen
  Variablen.
- **Infrastructure Manager.** Googles Dienst führt dieselben Terraform-Dateien in der Cloud
  aus statt auf deinem Rechner.
- **Scan, Alarm und Agent** aus Lektion 1 bis 4. Sie liessen sich genauso beschreiben, mit
  der Einschränkung zum Scan von oben.

---

## Übungen

Übung 1 und 2 brauchen das aufgebaute Projekt. Mach sie vor Schritt 10.

### Übung 1: ein Dataset hinzufügen und wieder entfernen

Füge in `infra/pipeline/main.tf` der Liste `datasets` ein fünftes Dataset `sandbox` hinzu.
Lass Claude Code planen und anwenden. Entferne `sandbox` danach wieder aus der Liste und
lass nochmals planen. Überlege vorher:

1. Was steht in der Summe des ersten Plans, was in der des zweiten?
2. Wie begründet Terraform im zweiten Plan, dass es das Dataset zerstören will?
3. Wer wendet den zweiten Plan an?

<details>
<summary>Antworten</summary>

1. `Plan: 1 to add, 0 to change, 0 to destroy.`, danach
   `Plan: 0 to add, 0 to change, 1 to destroy.`
2. Mit zwei Zeilen: `# google_bigquery_dataset.ds["sandbox"] will be destroyed` und
   `# (because key ["sandbox"] is not in for_each map)`. Eine Ressource aus der Beschreibung
   zu streichen ist für Terraform der Auftrag, sie zu zerstören.
3. Du. Der Befehl gehört unter **Selbst tippen**, im zweiten Terminal:
   `terraform -chdir=infra/pipeline apply NAME.tfplan`. Claude Code wendet laut `CLAUDE.md`
   keinen Plan an, der etwas zerstört.

</details>

### Übung 2: ein Lauf, der scheitert

Setze in `infra/pipeline/main.tf` beim Job `transform-gtfs` den Wert von `DBT_PROJECT` auf
`"${var.project_id}-falsch"`. Lass planen und anwenden. Verlange dann von Claude Code
ausdrücklich, die DAG einmal zu starten.

**Befehle**

```bash
gcloud composer environments run daeng-airflow --location=europe-west6 \
  dags trigger -- gtfs_pipeline
```

Beantworte nach dem Lauf drei Fragen:

1. Welcher Task scheitert? Was zeigt sein Log in der Airflow-Oberfläche?
2. Wo steht die Ursache als lesbare Meldung?
3. Was steht nach dem gescheiterten Lauf im Mart?

<details>
<summary>Antworten</summary>

1. `ingest` gelingt, `transform` scheitert, der Lauf endet mit `failed`. Das Log des Tasks
   nennt nur `failed with exit code: 2`.
2. Im Log der Execution von `transform-gtfs` in Cloud Run:
   `Not found: Project daeng-KÜRZEL-l5-XXXX-falsch`. Airflow weiss, dass der Job
   gescheitert ist. Warum, weiss nur der Job.
3. Dasselbe wie vorher. dbt ist gescheitert, bevor es eine Tabelle ersetzt hat.

</details>

Nimm die Zeile danach von Hand zurück, lass planen und anwenden, bis der Plan `No changes`
meldet. `git checkout` würde auch die Änderung aus Schritt 8 zurücknehmen.

### Übung 3: der fehlende Scan

Diese Übung braucht kein Projekt. Der Dataplex-Scan `trips-quality` aus Lektion 1 fehlt in
`infra/pipeline`, aus dem Grund in Schritt 11.

1. Warum kann Terraform den Scan nicht zusammen mit den Datasets anlegen?
2. Nenne zwei Wege, den Scan trotzdem mit Terraform zu verwalten, und je einen Nachteil.
3. Was bedeutet das für die Aussage, eine Datenplattform lasse sich mit einem einzigen
   Befehl aufbauen?

<details>
<summary>Antworten</summary>

1. Der Scan verlangt die Tabelle `raw.trips`. Terraform legt nur das Dataset an, die Tabelle
   entsteht bei der ersten Execution von `ingest-gtfs`.
2. Ein dritter Ordner `infra/checks`, der erst nach dem ersten Lauf angewendet wird. Der
   Nachteil ist ein weiterer Schritt in fester Reihenfolge. Oder Terraform legt `raw.trips`
   mit Schema selbst an. Dann gehört die Tabelle Terraform, und jede Änderung am Schema
   steht an zwei Stellen, in der Beschreibung und im Ingest.
3. Der Aufbau hat eine Reihenfolge, in deren Mitte Daten stehen: Infrastruktur, erster
   Lauf, Prüfungen. Jeder Teil ist ein Befehl. Dass sie in der richtigen Reihenfolge
   laufen, stellt ein Mensch sicher oder eine eigene Pipeline für die Plattform.

</details>

---

## Wenn etwas schiefgeht

| Schritt | Symptom | Ursache | Was tun |
|---|---|---|---|
| vor 1 | `terraform: command not found` | Terraform ist nicht installiert, oder das Terminal ist älter als die Installation. | Installieren wie in "Bevor es losgeht", dann ein neues Terminal öffnen. |
| 1 | `gcloud projects create` meldet eine Quote für Projekte. | Dein Konto darf kein weiteres Projekt anlegen. | Die Meldung der Lehrperson zeigen. Nichts löschen. |
| 1 | `Error: Invalid value for variable` mit `project_id muss -l5- enthalten` | In `terraform.tfvars` steht eine falsche Projekt-ID. | Die ID des neuen Projekts eintragen, in beiden Ordnern. |
| 1, 4 | `No credentials loaded. To use your gcloud credentials, run 'gcloud auth application-default login'` | Die Anmeldung für Programme fehlt oder ist abgelaufen. | Den genannten Befehl ausführen, dann den Plan nochmals. |
| 1 | `apply` bricht bei einer API oder bei der Rolle für `...-compute@developer.gserviceaccount.com` ab. | Die API oder das Compute-Standardkonto war noch nicht bereit. | `plan` und `apply` für `infra/basis` nochmals. Terraform legt nur an, was noch fehlt. |
| 1 | `apply` bricht bei `google_composer_environment.airflow` mit einem Fehler zur Version ab. | Die Version von Airflow in `infra/basis/variables.tf` wird nicht mehr angeboten. | Die Lehrperson nennt die aktuelle Version. In `infra/basis/terraform.tfvars` eine Zeile `image_version = "..."` ergänzen, dann `plan` und `apply` nochmals. |
| 1 | `apply` bricht bei `google_composer_environment.airflow` mit einem Fehler zu Quote oder Richtlinie ab. | Das Projekt darf die Umgebung so nicht anlegen. | Die Meldung der Lehrperson zeigen. Nichts von Hand löschen. |
| 1 | Das zweite Terminal wurde geschlossen, während die Umgebung entstand. | Die Umgebung entsteht in der Cloud weiter, aber Terraform hat sie nicht im State. | Warten, bis sie in [Managed Airflow](https://console.cloud.google.com/composer/environments) bereit ist. Dann `terraform -chdir=infra/basis import google_composer_environment.airflow projects/daeng-KÜRZEL-l5-XXXX/locations/europe-west6/environments/daeng-airflow`, danach `plan` und `apply`. |
| 3 | Der Build meldet, der Bucket oder die Ablage existiere nicht. | `infra/basis` ist noch nicht so weit. | Warten, bis im zweiten Terminal `Still creating...` für die Umgebung steht. |
| 4, 5 | `Error acquiring the state lock` | Im selben Ordner läuft schon ein Terraform-Befehl. | Warten, bis er fertig ist. Nie `-lock=false`. |
| 4 | Der Plan meldet `SERVICE_DISABLED` oder eine API sei nicht aktiviert. | `infra/basis` hat die APIs noch nicht eingeschaltet. | Zwei Minuten warten, Plan nochmals. |
| 5 | `apply` meldet, `airflow-sa` oder ein Image existiere nicht. | `infra/basis` ist noch nicht so weit, oder Schritt 3 fehlt. | Den fehlenden Teil abwarten oder nachholen. Dann Schritt 4 und 5 nochmals, denn der alte Plan gilt nicht mehr. |
| 6 | `gcloud composer` meldet, die Umgebung sei nicht bereit oder nicht gefunden. | Der Befehl im zweiten Terminal läuft noch. | Auf `Apply complete!` warten. |
| 6 | `gtfs_pipeline` steht nach fünf Minuten nicht in der Liste. | Airflow konnte die Datei nicht einlesen. | `dags list-import-errors` zeigt den Fehler. Mit `git diff dags/` nachsehen, ob die Datei verändert wurde. |
| 6 | Es gibt zwei Läufe. | Jemand hat zusätzlich `dags trigger` ausgeführt. | Warten. Der zweite Lauf lädt dieselbe Version nochmals und ändert das Ergebnis nicht. |
| Übung 2 | Der gescheiterte Lauf dauert rund 14 Minuten statt drei. | Airflow wiederholt den Task zweimal, mit fünf Minuten Abstand. | In `dags/gtfs_pipeline.py` nachsehen, ob `default_args={"retries": 0}` noch dasteht. |
| 6 | Der Task `ingest` scheitert mit `403` oder `PERMISSION_DENIED`. | Die Rechte von `airflow-sa` auf den Jobs gelten noch nicht. | Zwei Minuten warten. Dann in der Airflow-Oberfläche den Task leeren (englisch Clear), damit er nochmals läuft. |
| 7 | Die `feed_version` ist in den zwei Projekten verschieden. | Das alte Projekt hat die neueste Version noch nicht geladen. | Nach der nächsten Execution von `gtfs-pipeline` am Montag oder Donnerstag nochmals vergleichen. |
| 9 | Der Plan meldet `No changes`, obwohl du den Job geändert hast. | Der `gcloud`-Befehl hat das alte Projekt getroffen. Dort hatte der Job schon 1 GiB, es ist nichts verändert. | Mit `gcloud config get-value project` prüfen, das neue Projekt aktiv setzen und den Befehl nochmals ausführen. |
| 10 | `destroy` bricht ab und nennt eine Ressource. | meist eine Abhängigkeit, die noch im Löschen ist | Denselben Befehl nochmals ausführen. Terraform zerstört nur, was noch da ist. |
| 10 | Nach beiden `destroy` zeigt die Console noch eine Umgebung. | Das Löschen ist gescheitert oder noch nicht fertig. | Zehn Minuten warten. Steht sie dann noch da, die Umgebung in [Managed Airflow](https://console.cloud.google.com/composer/environments) von Hand löschen. Letzter Ausweg: das neue Projekt in der Console beenden (englisch Shut down). |
| alle | Claude Code weigert sich, einen Plan anzuwenden. | Der Plan zerstört etwas. So verlangt es die Regel in `CLAUDE.md`. | Den Plan lesen und selbst anwenden, im zweiten Terminal. |
| alle | Claude Code sagt, ein Befehl sei gesperrt, und nennt den Auto-Modus. | Der Auto-Modus lässt diesen Befehl nicht zu. Ein Fehler liegt nicht vor. | Den Befehl lesen, mit der Liste vergleichen und mit der `!`-Zeile ausführen, die Claude Code anbietet. |
| alle | Claude Code will etwas ausführen, das nicht in der Liste steht. | | Nicht freigeben. Frag im Chat, warum. |
