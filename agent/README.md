# agent: Triage einer fehlgeschlagenen Pipeline

Cloud-Run-Job `triage`: bekommt die ID einer fehlgeschlagenen Execution des Workflows
`gtfs-pipeline`, liest mit zehn eigenen Lese-Tools und dem BigQuery-Tool von ADK nach
(Execution, Jobs und ihre Logs, Audit-Log, Scan-Spezifikation und -Ergebnisse, Builds,
Load-Jobs, BigQuery lesend), und schreibt eine Diagnose als Zeile nach `ops.incidents`:
Kategorie, was geschah, wo nachschauen, Fakten, Schlussfolgerungen, Ursache, vorgeschlagene
Massnahme, Konfidenz. Er führt nichts aus.

Dateien: `main.py` (Schema, Instruction, Agent, Lauf), `tools.py` (die Tools),
`requirements.txt`, `Dockerfile`, `SPEC.md` (was der Agent darf und was nicht), `views/` (zwei
Views auf `ops.incidents` für Menschen, `ops.v_incidents` und `ops.v_tool_calls`, legt die
Person an, nicht der Job).

Aufruf als Job: `gcloud run jobs execute triage --region europe-west6 --args <execution-id>`.
Selbsttest der Rollen: `--args --selftest`.

Umgebungsvariablen: `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION` (Vertex, `eu`),
`GOOGLE_GENAI_USE_VERTEXAI=1`. Optional `MODEL` (Standard `gemini-3.8-flash`), `PIPELINE_REGION`,
`WORKFLOW_NAME`, `DATASCAN_NAME`, `PIPELINE_JOBS`, `OPS_DATASET`, `MAX_LLM_CALLS` (Standard 30),
`TIME_BUDGET_SECONDS` (Standard 600, danach eine Zeile mit Kategorie unklar statt keiner),
`OPS_WRITE=0` zum Testen ohne Schreiben.

## Rollen des Service-Accounts `triage-sa`

Genau diese zehn, keine weitere. Neun auf dem Projekt, eine auf dem Dataset `ops`.

| Rolle | Wo | Wofür |
|---|---|---|
| `roles/workflows.viewer` | Projekt | Workflow und seine Executions lesen |
| `roles/run.viewer` | Projekt | Cloud-Run-Jobs und ihre Executions lesen |
| `roles/logging.viewer` | Projekt | Logzeilen und Audit-Log lesen |
| `roles/dataplex.dataScanDataViewer` | Projekt | Regeln und Ergebnisse des Scans lesen |
| `roles/cloudbuild.builds.viewer` | Projekt | Builds lesen: wann wer welchen Job deployt hat |
| `roles/bigquery.jobUser` | Projekt | Abfragen ausführen |
| `roles/bigquery.metadataViewer` | Projekt | Tabellen und Partitionen mit Zeilenzahlen sehen, ohne Zeilen |
| `roles/bigquery.resourceViewer` | Projekt | Load-Jobs anderer Konten sehen |
| `roles/aiplatform.user` | Projekt | Gemini über Vertex AI aufrufen |
| `roles/bigquery.dataEditor` (`WRITER`) | nur Dataset `ops` | Tabelle `ops.incidents` anlegen und eine Zeile schreiben |

Keine Leserolle auf `raw`: Der Agent sieht Zeilenzahlen und Metadaten, keine Daten.
