# Exkurs: Terraform

Fünf Minuten Hintergrund zu [Lektion 5](LEKTION-5.md): welches Problem Terraform löst, wie
es arbeitet, und wie das an einem einzelnen Bucket aussieht. Die Lektion lässt sich auch
ohne diesen Exkurs durcharbeiten.

## Wozu

In Lektion 1 und 2 ist dein Projekt Befehl für Befehl entstanden: ein Bucket, Datasets,
Service-Accounts, Rollen, Jobs. Jeder Befehl hat getan, was er sollte. Drei Fragen
beantwortet aber kein Befehl:

| Frage | Nur mit Befehlen | Mit Terraform |
|---|---|---|
| Wie soll das Projekt aussehen? | Das steht in keiner Datei. Man liest es am Projekt selbst ab. | Es steht in Dateien im Repo. |
| Wie entsteht dasselbe ein zweites Mal? | Alle Befehle wiederholen, in der richtigen Reihenfolge. | Dieselben Dateien auf ein anderes Projekt anwenden. |
| Hat jemand von Hand etwas verändert? | Das fällt niemandem auf. | Der nächste Plan zeigt es. |

Der Ansatz heisst Infrastructure as Code: Infrastruktur wird wie Code in Dateien
beschrieben, in Git abgelegt und vor einer Änderung gegengelesen. Terraform ist ein weit
verbreitetes Programm dafür und arbeitet mit jeder grossen Cloud.

## Die Idee

Ein Befehl sagt, was zu tun ist. Eine Beschreibung sagt, was sein soll. Terraform liest die
Beschreibung, sieht nach, was im Projekt existiert, und führt nur den Unterschied aus.

```mermaid
flowchart LR
  B["Beschreibung<br/>Dateien .tf im Repo"]
  P["Plan<br/>1 to add, 0 to change, 0 to destroy"]
  G["Projekt<br/>in Google Cloud"]
  B -- terraform plan --> P
  G -. wird gelesen .-> P
  P -- terraform apply --> G
```

| Schritt | Befehl | Was passiert |
|---|---|---|
| beschreiben | Dateien schreiben | Du hältst fest, was existieren soll. |
| planen | `terraform plan` | Terraform vergleicht die Beschreibung mit dem Projekt und zeigt, was es anlegen, ändern oder zerstören würde. Es ändert noch nichts. |
| anwenden | `terraform apply` | Terraform führt den Plan aus und hält im State fest, was es angelegt hat. |

## Ein Beispiel

Ein Bucket, zuerst als Befehl, wie in Lektion 1:

```bash
gcloud storage buckets create gs://mein-projekt-notizen --location=europe-west6
```

Derselbe Bucket als Beschreibung:

```hcl
resource "google_storage_bucket" "notizen" {
  name     = "mein-projekt-notizen"
  location = "europe-west6"
}
```

In der Datei steht kein "anlegen". Was zu tun ist, leitet Terraform selbst ab. Im leeren
Projekt meldet `terraform plan`, gekürzt:

```
  # google_storage_bucket.notizen will be created
  + resource "google_storage_bucket" "notizen" {
      + location                    = "EUROPE-WEST6"
      + name                        = "mein-projekt-notizen"
      + storage_class               = "STANDARD"
    }

Plan: 1 to add, 0 to change, 0 to destroy.
```

Nach `terraform apply` existiert der Bucket. Ab dann hängt die Antwort des Plans davon ab,
was sich seither geändert hat:

| Was seit dem letzten Anwenden passiert ist | Was der nächste Plan meldet |
|---|---|
| nichts | `No changes. Your infrastructure matches the configuration.` |
| Du gibst dem Block ein Label. | `Plan: 0 to add, 1 to change, 0 to destroy.` |
| Jemand löscht den Bucket von Hand in der Console. | `Plan: 1 to add, 0 to change, 0 to destroy.` |
| Du löschst den Block aus der Datei. | `Plan: 0 to add, 0 to change, 1 to destroy.` |

Die letzte Zeile ist die wichtigste: Was nicht mehr in der Beschreibung steht, will
Terraform zerstören. Darum liest jemand jeden Plan, bevor er angewendet wird.

## Begriffe

| Begriff | Bedeutung |
|---|---|
| Ressource | eine Sache, die Terraform verwaltet: ein Bucket, ein Dataset, eine Rolle. In der Datei ist sie ein Block `resource`. |
| Provider | ein Zusatz zu Terraform, der eine Plattform kennt: welche Arten von Ressourcen es gibt und wie man sie anlegt, ändert und löscht. Der Provider für Google Cloud heisst `hashicorp/google`. |
| Plan | der Unterschied zwischen Beschreibung und Projekt, als Liste von Änderungen |
| State | die Datei, in der Terraform festhält, was es angelegt hat. Ohne sie weiss Terraform nicht, was ihm gehört. |
| `apply`, `destroy` | einen Plan ausführen. Alles zerstören, was beschrieben ist. |
| HCL | die Sprache der Dateien mit der Endung `.tf` |

## Gut zu wissen

- **Terraform legt den Rahmen an, nicht den Inhalt.** Es erzeugt Datasets, Jobs und Rollen.
  Es schreibt keinen Code, baut keine Tabellen und kennt keine Daten.
- **Terraform sieht nur, was in seinem State steht.** Was jemand daneben von Hand anlegt,
  kommt in keinem Plan vor.
- **Terraform und OpenTofu.** Terraform stammt von HashiCorp, seit 2025 ein Teil von IBM.
  OpenTofu ist die offene Abspaltung und liest dieselben Dateien.

## Weiterlesen

| Seite | Was du dort findest |
|---|---|
| [What is Terraform?](https://developer.hashicorp.com/terraform/intro) | die Einführung des Herstellers, mit den drei Schritten Write, Plan, Apply |
| [Get Started: Google Cloud](https://developer.hashicorp.com/terraform/tutorials/gcp-get-started) | das Tutorial des Herstellers: installieren, eine Ressource anlegen, ändern, zerstören |
| [Terraform on Google Cloud](https://docs.cloud.google.com/docs/terraform) | Googles Dokumentation zu Terraform |
| [Provider hashicorp/google](https://registry.terraform.io/providers/hashicorp/google/latest/docs) | das Nachschlagewerk: jede Ressource mit allen Feldern, zum Beispiel `google_storage_bucket` |
| [OpenTofu](https://opentofu.org/docs/) | die Dokumentation der offenen Abspaltung |
| Kief Morris: Infrastructure as Code, 3. Auflage, O'Reilly 2025 | das Buch zum Ansatz, unabhängig vom Programm |
