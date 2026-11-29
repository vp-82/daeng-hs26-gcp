"""Musterlösung zur dritten Übung in Lektion 4: das fehlende Tool.

Der Agent liest in Schritt 8, dass der Load-Job mit WRITE_APPEND schreibt und dass kurz davor
ein Deploy war. Die Codeänderung selbst sieht er nicht, dafür hat er kein Tool. Dieses hier
holt die Quellarchive der letzten drei Deployments eines Jobs aus dem Bucket, in dem Cloud Run
sie ablegt (run-sources-PROJEKT-ID-REGION, als ZIP), und gibt die Unterschiede zwischen je zwei
aufeinanderfolgenden Builds zurück, mit ihren Zeiten. Drei statt zwei, weil nach Schritt 10
der neueste Build die Reparatur ist: Das Modell kennt die Zeit der Execution und wählt das
Paar davor. Damit wird aus der Schlussfolgerung ein Fakt.

Einbauen: die Funktion ans Ende von agent/tools.py kopieren, in die Liste ALL eintragen,
triage-sa die Rolle Storage Object Viewer auf dem Bucket run-sources-PROJEKT-ID-europe-west6
geben, den Job triage neu deployen, --selftest, dann die Triage für die Execution aus
Schritt 8 nochmals starten.
"""

import difflib
import io
import tarfile
import zipfile

# Diese drei Namen gibt es in agent/tools.py schon, hier stehen sie nur, damit die Datei für
# sich lesbar ist.
PROJECT = REGION = None
_check_job = _ts = None

MAX_DIFF_LINES = 100


def _members(data: bytes):
    # Cloud Run legt die Quelle als ZIP ab, Cloud Build direkt als tgz. Beides lesen.
    buf = io.BytesIO(data)
    if zipfile.is_zipfile(buf):
        with zipfile.ZipFile(buf) as zf:
            for info in zf.infolist():
                if not info.is_dir():
                    yield info.filename, info.file_size, lambda i=info: zf.read(i)
    else:
        buf.seek(0)
        with tarfile.open(fileobj=buf, mode="r:*") as tf:
            for m in tf.getmembers():
                if m.isfile():
                    yield m.name, m.size, lambda m=m: tf.extractfile(m).read()


def _source_files(client, bucket: str, obj: str, generation) -> dict[str, list[str]]:
    # Das Quellarchiv eines Builds: pro Textdatei ihre Zeilen. Binärdateien und grosse Dateien
    # werden übersprungen, das Modell soll Code sehen, keine Bilder.
    blob = client.bucket(bucket).blob(obj, generation=generation or None)
    files = {}
    for name, size, read in _members(blob.download_as_bytes()):
        if size > 200_000:
            continue
        try:
            files[name] = read().decode("utf-8").splitlines()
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
    """Die Änderungen im Quellcode zwischen den letzten drei erfolgreichen Deployments eines Jobs
    der Pipeline (ingest-gtfs oder transform-gtfs): pro Paar aufeinanderfolgender Builds die Zeit
    beider Builds, die geänderten Dateien und ein Unified Diff, zusammen höchstens 100 Zeilen,
    neuestes Paar zuerst. Wähle das Paar, dessen neuerer Build vor der Execution liegt. Das ist
    die Änderung selbst, nicht nur ihre Wirkung."""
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
        if len(builds) == 3:
            break
    if len(builds) < 2:
        return {"job": job_name, "note": "weniger als zwei erfolgreiche Builds mit Quellarchiv gefunden"}
    client = storage.Client(project=PROJECT)
    files = [_source_files(client, b["bucket"], b["object"], b["generation"]) for b in builds]
    pairs, budget = [], MAX_DIFF_LINES
    for i in range(len(builds) - 1):
        new, old = builds[i], builds[i + 1]
        changed, lines = _diff(files[i + 1], files[i], f"Build {old['time']}", f"Build {new['time']}")
        pairs.append({"old_build": {"id": old["id"], "time": old["time"]},
                      "new_build": {"id": new["id"], "time": new["time"]},
                      "changed_files": changed, "diff": lines[:budget],
                      "truncated": len(lines) > budget})
        budget = max(0, budget - len(lines))
    return {"job": job_name, "pairs": pairs}
