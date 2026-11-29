-- Eine Zeile pro Vorfall, lesbar, neueste zuerst. Das ist die Tabelle, die ein Mensch öffnet,
-- wenn die E-Mail kommt. WHERE status = 'offen' ist die Liste am Morgen.
CREATE OR REPLACE VIEW ops.vorfaelle AS
SELECT
  FORMAT_TIMESTAMP('%Y-%m-%d %H:%M', created_at, 'Europe/Zurich') AS erstellt,
  status,
  category AS kategorie,
  confidence AS konfidenz,
  what_happened AS was_geschah,
  cause AS ursache,
  proposed_fix AS vorschlag,
  ARRAY_TO_STRING(facts, '\n') AS fakten,
  ARRAY_TO_STRING(inferences, '\n') AS schluesse,
  ARRAY_TO_STRING(where_to_look, '\n') AS wo_nachschauen,
  ARRAY_LENGTH(JSON_QUERY_ARRAY(tool_calls)) AS werkzeugaufrufe,
  CAST(ROUND(duration_seconds) AS INT64) AS sekunden,
  prompt_tokens,
  output_tokens,
  model_version AS modell,
  closed_by AS geschlossen_von,
  FORMAT_TIMESTAMP('%Y-%m-%d %H:%M', closed_at, 'Europe/Zurich') AS geschlossen_am,
  workflow_execution AS execution_id,
  incident_id,
  created_at
FROM ops.incidents
ORDER BY created_at DESC;
