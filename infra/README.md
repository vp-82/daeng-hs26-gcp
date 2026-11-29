# infra: die Pipeline aus Lektion 1 und 2 als Beschreibung

Terraform-Dateien für Lektion 5. Sie gelten nur für das zweite Projekt, dessen ID `-l5-` enthält. Mit jeder anderen ID bricht `terraform plan` ab.

`basis/`: was zuerst da sein muss und lange braucht. Neun APIs, die Ablage `daeng` für Images, die Rolle für Cloud Build, zwei Buckets, `airflow-sa` und die Airflow-Umgebung `daeng-airflow`. 17 Ressourcen. Die Umgebung braucht rund 25 Minuten und kostet pro Stunde, solange sie existiert.
`pipeline/`: der Bucket `PROJEKT-ID-raw`, vier Datasets, `ingest-sa` und `transform-sa` mit ihren Rollen, die Jobs `ingest-gtfs` und `transform-gtfs`, und die Rechte, mit denen Airflow die Jobs startet. 17 Ressourcen.
Warum zwei Ordner: Jeder Ordner hat seinen eigenen State. So lässt sich die Pipeline planen, ändern und zerstören, ohne die Umgebung anzufassen.

Nicht beschrieben: die Images (Cloud Build), die Tabellen (Ingest-Job und dbt) und die DAG (`dags/gtfs_pipeline.py`, eine Datei im Bucket der Umgebung).

Ablauf pro Ordner, aus dem Ordner `daeng-hs26-gcp`: eine Datei `terraform.tfvars` mit `project_id`, dann `terraform -chdir=infra/ORDNER init`, `plan -out=NAME.tfplan` und `apply NAME.tfplan`.
Abbauen: zuerst `pipeline`, dann `basis`, je mit `terraform -chdir=infra/ORDNER destroy`, von Hand getippt.

Nicht im Repo: `terraform.tfvars`, `terraform.tfstate`, Plan-Dateien und `.terraform/` (siehe `.gitignore`).
Im Repo: `.terraform.lock.hcl`, damit alle denselben Provider benutzen (hashicorp/google 8.12.0, hashicorp/time 0.14.2).
