-- Eine Zeile pro Vorfall, lesbar, neueste zuerst. Das ist die View, die ein Mensch öffnet,
-- wenn die E-Mail kommt. WHERE status = 'offen' ist die Liste am Morgen.
-- Die Spalten heissen wie in ops.incidents. Die drei Listen sind hier Text mit einer Zeile pro
-- Eintrag, und die Zeiten stehen zusätzlich als Text in Schweizer Zeit (created_local,
-- closed_local).
CREATE OR REPLACE VIEW ops.v_incidents AS
SELECT
  FORMAT_TIMESTAMP('%Y-%m-%d %H:%M', created_at, 'Europe/Zurich') AS created_local,
  status,
  category,
  confidence,
  what_happened,
  cause,
  proposed_fix,
  ARRAY_TO_STRING(facts, '\n') AS facts,
  ARRAY_TO_STRING(inferences, '\n') AS inferences,
  ARRAY_TO_STRING(where_to_look, '\n') AS where_to_look,
  ARRAY_LENGTH(JSON_QUERY_ARRAY(tool_calls)) AS tool_call_count,
  CAST(ROUND(duration_seconds) AS INT64) AS duration_seconds,
  prompt_tokens,
  output_tokens,
  model_version,
  closed_by,
  FORMAT_TIMESTAMP('%Y-%m-%d %H:%M', closed_at, 'Europe/Zurich') AS closed_local,
  workflow_execution,
  incident_id,
  created_at
FROM ops.incidents
ORDER BY created_at DESC;
