# Exkurs: Airflow

Fünf Minuten Hintergrund zu [Lektion 5](LEKTION-5.md): welches Problem Airflow löst, wie es
arbeitet, und wie das an einer Pipeline mit zwei Schritten aussieht. Die Lektion lässt sich
auch ohne diesen Exkurs durcharbeiten.

## Wozu

Eine Pipeline besteht aus mehreren Schritten, die in einer Reihenfolge laufen: zuerst laden,
dann transformieren. Ein Zeitplan allein, wie cron oder Cloud Scheduler, startet einen Job
zu einer Uhrzeit. Mehr weiss er nicht.

| Aufgabe | Ein Zeitplan allein | Ein Orchestrator |
|---|---|---|
| einen Job zu einer Uhrzeit starten | ja | ja |
| B erst starten, wenn A fertig ist | nein. Man schätzt die Dauer von A und lässt Abstand. | ja |
| B nicht starten, wenn A gescheitert ist | nein | ja |
| sehen, was letzte Woche lief und was scheiterte | nur über die Logs jedes einzelnen Jobs | eine Oberfläche für alle Läufe |
| einen gescheiterten Schritt nochmals starten | von Hand, mit dem Befehl des Jobs | pro Schritt, in der Oberfläche |

Ein Programm für diese Aufgaben heisst Orchestrator. In Lektion 2 ist es Workflows, ein
Dienst von Google. Airflow ist ein weit verbreiteter offener Orchestrator und läuft in
jeder Cloud und auf dem eigenen Rechner.

## Die Idee

- **Die Pipeline ist eine Python-Datei.** Sie nennt die Schritte, in Airflow Tasks, und sagt,
  welcher Task auf welchen wartet. Das Ganze heisst DAG.
- **Airflow führt die Datei nach Zeitplan aus.** Für jeden Termin legt es einen Lauf an und
  startet die Tasks in der Reihenfolge ihrer Abhängigkeiten.
- **Jeder Task hat in jedem Lauf einen Zustand.** Scheitert ein Task, starten die Tasks
  nicht, die auf ihn warten.
- **Airflow ordnet die Arbeit an und erledigt sie nicht selbst.** In Lektion 5 läuft die
  Arbeit in zwei Cloud-Run-Jobs. Airflow startet sie, wartet und hält das Ergebnis fest.

DAG steht für Directed Acyclic Graph, einen gerichteten Graphen ohne Kreis: Jeder Task hat
Vorgänger und Nachfolger, und kein Weg führt im Kreis zurück.

## Ein Beispiel

Eine Pipeline mit zwei Tasks, die jeden Tag um 6 Uhr läuft:

```python
import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

with DAG(
    dag_id="tagesbericht",
    schedule="0 6 * * *",
    start_date=pendulum.datetime(2026, 11, 1, tz="Europe/Zurich"),
    catchup=False,
) as dag:
    laden = BashOperator(task_id="laden", bash_command="echo 'Daten geladen'")
    auswerten = BashOperator(task_id="auswerten", bash_command="echo 'Bericht fertig'")

    laden >> auswerten
```

| Zeile | Bedeutung |
|---|---|
| `with DAG(...)` | die Pipeline mit ihrem Namen und ihrem Zeitplan |
| `schedule="0 6 * * *"` | jeden Tag um 6 Uhr, in der Schreibweise von cron |
| `BashOperator(...)` | ein Task. Ein Operator ist eine Vorlage für eine Art von Arbeit, hier ein Befehl in der Shell. |
| `laden >> auswerten` | die Abhängigkeit: `auswerten` wartet auf `laden` |

So sehen zwei Läufe aus, einmal ohne Fehler und einmal mit einem Befehl in `laden`, der
scheitert. Getestet mit Airflow 3.4.0:

| Lauf | Task `laden` | Task `auswerten` | Der Lauf |
|---|---|---|---|
| ohne Fehler | `success` | `success` | `success` |
| `laden` scheitert | `failed` | `upstream_failed` | `failed` |

`upstream_failed` heisst: Der Task ist nicht gestartet, weil ein Task vor ihm gescheitert
ist. Die DAG in Lektion 5 hat dieselbe Form. Statt `BashOperator` steht dort
`CloudRunExecuteJobOperator`, der einen Cloud-Run-Job startet.

## Begriffe

| Begriff | Bedeutung |
|---|---|
| DAG | die Pipeline: Tasks und ihre Abhängigkeiten, als Python-Datei. Die Oberfläche von Airflow schreibt "Dag". |
| Task | ein Schritt der Pipeline |
| Operator | eine Vorlage für einen Task: einen Befehl ausführen, eine Abfrage schicken, einen Cloud-Run-Job starten |
| Lauf | eine Ausführung der DAG für einen Termin. Airflow nennt ihn Dag Run. |
| Scheduler | der Teil von Airflow, der Läufe anlegt und Tasks startet |
| Umgebung | eine laufende Installation von Airflow. Bei Google heisst der Dienst Managed Service for Apache Airflow, früher Cloud Composer. |

## Gut zu wissen

- **Airflow muss laufen, auch wenn nichts zu tun ist.** Scheduler, Datenbank und Oberfläche
  sind ständig in Betrieb. Darum kostet die Umgebung in Lektion 5 pro Stunde. Workflows aus
  Lektion 2 kostet nur, wenn etwas läuft.
- **Der Zeitplan gehört zur Pipeline.** Er steht in derselben Datei wie die Tasks. In
  Lektion 2 ist er ein eigener Scheduler-Job.
- **Eine DAG ist Code.** Sie liegt in Git, und eine neue Fassung ist eine neue Datei im
  Ordner, den Airflow liest.

## Weiterlesen

| Seite | Was du dort findest |
|---|---|
| [Architecture Overview](https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/overview.html) | DAG, Task, Operator und die Bestandteile von Airflow, aus der Dokumentation des Projekts |
| [Airflow 101: Building Your First Workflow](https://airflow.apache.org/docs/apache-airflow/stable/tutorial/fundamentals.html) | das erste Tutorial des Projekts, Zeile für Zeile erklärt |
| [Managed Service for Apache Airflow](https://docs.cloud.google.com/composer/docs) | Googles Dokumentation zum Dienst aus Lektion 5 |
| [Operatoren für Cloud Run](https://airflow.apache.org/docs/apache-airflow-providers-google/stable/operators/cloud/cloud_run.html) | der Operator, den die DAG in Lektion 5 benutzt |
| [Data Pipelines with Apache Airflow, Second Edition](https://www.manning.com/books/data-pipelines-with-apache-airflow-second-edition) | das Buch dazu, Manning 2026, überarbeitet für Airflow 3 |
