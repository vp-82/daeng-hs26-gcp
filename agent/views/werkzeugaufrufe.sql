-- Ein Werkzeugaufruf pro Zeile, in der Reihenfolge, in der der Agent sie gemacht hat.
-- Das ist der Nachweis: was er gelesen hat, bevor er etwas behauptet.
CREATE OR REPLACE VIEW ops.werkzeugaufrufe AS
SELECT
  FORMAT_TIMESTAMP('%Y-%m-%d %H:%M', i.created_at, 'Europe/Zurich') AS erstellt,
  i.category AS kategorie,
  pos + 1 AS nr,
  JSON_VALUE(c, '$.tool') AS werkzeug,
  JSON_QUERY(c, '$.args') AS argumente,
  INT64(c.chars) AS zeichen,
  JSON_VALUE(c, '$.response_head') AS antwort_anfang,
  i.workflow_execution AS execution_id,
  i.incident_id
FROM ops.incidents AS i,
  UNNEST(JSON_QUERY_ARRAY(i.tool_calls)) AS c WITH OFFSET AS pos
ORDER BY i.created_at DESC, pos;
