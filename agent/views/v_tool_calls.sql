-- Ein Tool Call pro Zeile, in der Reihenfolge, in der der Agent sie gemacht hat.
-- Das ist der Nachweis: was er gelesen hat, bevor er etwas behauptet.
-- tool, args, chars und response_head heissen wie die Felder im JSON der Spalte tool_calls.
CREATE OR REPLACE VIEW ops.v_tool_calls AS
SELECT
  FORMAT_TIMESTAMP('%Y-%m-%d %H:%M', i.created_at, 'Europe/Zurich') AS created_local,
  i.category,
  pos + 1 AS call_no,
  JSON_VALUE(c, '$.tool') AS tool,
  JSON_QUERY(c, '$.args') AS args,
  INT64(c.chars) AS chars,
  JSON_VALUE(c, '$.response_head') AS response_head,
  i.workflow_execution,
  i.incident_id
FROM ops.incidents AS i,
  UNNEST(JSON_QUERY_ARRAY(i.tool_calls)) AS c WITH OFFSET AS pos
ORDER BY i.created_at DESC, pos;
