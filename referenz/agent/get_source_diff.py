"""Musterlösung zur dritten Übung in Lektion 4: das fehlende Werkzeug.

Der Agent liest in Schritt 8, dass der Load-Job mit WRITE_APPEND schreibt und dass kurz davor
ein Deploy war. Die Codeänderung selbst sieht er nicht, dafür hat er kein Werkzeug. Dieses hier
holt die Quellarchive der letzten zwei Deployments eines Jobs aus dem Cloud-Build-Bucket und
gibt den Unterschied zurück. Damit wird aus dem Schluss ein Fakt.

Einbauen: die Funktion ans Ende von agent/tools.py kopieren, in die Liste ALL eintragen,
triage-sa die Rolle Storage Object Viewer auf dem Bucket PROJEKT-ID_cloudbuild geben, den Job
triage neu deployen, dann die Triage für die Execution aus Schritt 8 nochmals starten.
"""

import difflib
import io
import tarfile

# Diese drei Namen gibt es in agent/tools.py schon, hier stehen sie nur, damit die Datei für
# sich lesbar ist.
PROJECT = REGION = None
_check_job = _ts = None

MAX_DIFF_LINES = 100


def _source_files(client, bucket: str, obj: str, generation) -> dict[str, list[str]]:
    # Das Quellarchiv eines Builds: pro Textdatei ihre Zeilen. Binärdateien und grosse Dateien
    # werden übersprungen, das Modell soll Code sehen, keine Bilder.
    blob = client.bucket(bucket).blob(obj, generation=generation or None)
    data = blob.download_as_bytes()
    files = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:*") as tf:
        for m in tf.getmembers():
            if not m.isfile() or m.size > 200_000:
                continue
            raw = tf.extractfile(m).read()
            try:
                files[m.name] = raw.decode("utf-8").splitlines()
            except UnicodeDecodeError:
                continue
    return files


def _diff(old: dict[str, list[str]], new: dict[str, list[str]], old_label: str, new_label: str) -> tuple[list[str], list[str]]:
    # Unified Diff über alle Dateien, die sich unterscheiden, mit zwei Zeilen Kontext.
    changed, lines = [], []
    for name in sorted(set(old) | set(new)):
        if old.get(name) == new.get(name):
            continue
        changed.append(name)
        lines += list(difflib.unified_diff(old.get(name, []), new.get(name, []),
                                           fromfile=f"{name} ({old_label})",
                                           tofile=f"{name} ({new_label})", lineterm="", n=2))
    return changed, lines


def get_source_diff(job_name: str) -> dict:
    """Unterschied im Quellcode zwischen den letzten zwei erfolgreichen Deployments eines Jobs der
    Pipeline (ingest-gtfs oder transform-gtfs): welche Dateien sich geändert haben und ein
    Unified Diff davon, höchstens 100 Zeilen, dazu Zeit und ID der zwei verglichenen Builds.
    Das ist die Änderung selbst, nicht nur ihre Wirkung."""
    from google.cloud import storage
    from google.cloud.devtools import cloudbuild_v1

    _check_job(job_name)
    req = cloudbuild_v1.ListBuildsRequest(project_id=PROJECT, page_size=50,
                                          parent=f"projects/{PROJECT}/locations/{REGION}")
    builds = []
    for b in cloudbuild_v1.CloudBuildClient().list_builds(request=req):
        src = b.source.storage_source
        if f"job_{job_name}" in b.tags and b.status.name == "SUCCESS" and src.bucket:
            builds.append({"id": b.id, "time": _ts(b.create_time), "bucket": src.bucket,
                           "object": src.object_, "generation": src.generation})
        if len(builds) == 2:
            break
    if len(builds) < 2:
        return {"job": job_name, "note": "weniger als zwei erfolgreiche Builds mit Quellarchiv gefunden"}
    new, old = builds
    client = storage.Client(project=PROJECT)
    old_files = _source_files(client, old["bucket"], old["object"], old["generation"])
    new_files = _source_files(client, new["bucket"], new["object"], new["generation"])
    changed, lines = _diff(old_files, new_files, f"Build {old['time']}", f"Build {new['time']}")
    return {"job": job_name,
            "old_build": {"id": old["id"], "time": old["time"]},
            "new_build": {"id": new["id"], "time": new["time"]},
            "changed_files": changed, "diff": lines[:MAX_DIFF_LINES],
            "truncated": len(lines) > MAX_DIFF_LINES}
