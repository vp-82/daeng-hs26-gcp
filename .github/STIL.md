# Stil der Tutorials

Diese Datei ist für alle, die eine Lektion schreiben oder überarbeiten, auch für Claude Code.
Wer eine Lektion nur durcharbeitet, braucht sie nicht. Lektion 4 ist die Vorlage.

Die Leserinnen und Leser kennen SQL in Grundzügen und Google Cloud kaum. Sie arbeiten mit
Claude Code und lesen den Text neben dem Terminal, oft nur abschnittsweise. Der Text muss
darum beim Überfliegen funktionieren: Wer nur die Kästen, Tabellen und Codeblöcke liest,
kommt durch die Lektion.

## 1. Aufbau einer Lektion

| Abschnitt | Inhalt |
|---|---|
| Kasten "Diese Lektion braucht einen Abbau" | nur wenn die Lektion etwas startet, das weiter kostet: rot, ganz oben, mit dem Preis und einem Link auf den Schritt, der abbaut |
| Kasten "Am Ende dieser Lektion" | drei bis fünf Ergebnisse, die man prüfen kann |
| Worum es geht | das Problem, die Idee der Lektion, was gebaut wird. Höchstens fünf kurze Absätze. |
| Der Fall | nur wenn die Lektion auf einem fachlichen Problem beruht: wer fragt, welche Antwort er bekommt, und ein Beispiel vom Rohtext bis zum Ergebnis. Eine oder zwei Grafiken, dazu Tabellen. |
| Der Ablauf | nur wenn Dinge nebeneinander laufen: eine Tabelle Schritt mal Strang |
| Die Karte | ein Mermaid-Diagramm der Artefakte, jedes mit dem Schritt, in dem es entsteht |
| Bevor es losgeht | Voraussetzungen, Befehle zum Start, was im Repo neu ist |
| Schritte | nummeriert, jeder nach dem Aufbau in Abschnitt 2 |
| Was jetzt läuft | der Zustand am Ende, als Liste und Tabellen |
| Übungen | je eine Aufgabe, Lösungen und Antworten eingeklappt |
| Wenn etwas schiefgeht | eine Tabelle: Schritt, Symptom, Ursache, Was tun |

Ein Schritt hat ein Thema. Tut ein Schritt zwei Dinge, wird er geteilt (6a, 6b). So bleiben
die Nummern der anderen Schritte stehen. Die Überschrift nennt dieses Thema als Nomen oder
als Tätigkeit: "Vorfall 1 reparieren", "Tool Calls und Kosten".

### Exkurs

Ein Exkurs erklärt ein Programm, das eine Lektion benutzt und nicht selbst einführt:
`docs/EXKURS-NAME.md`. Er hat keine Schritte, keine Prompts und keine Kästen, und er ist in
fünf Minuten gelesen, höchstens rund 150 Zeilen.

Läuft ein Programm durch mehrere Lektionen, wie dbt, darf der Exkurs tiefer gehen. Dann
folgen nach dem Beispiel Abschnitte zum Nachschlagen, jeder mit einer Tabelle und einer
Spalte "Im Kurs", und ein Abschnitt mit einer Zeile pro Lektion. Der erste Absatz sagt, bis
wohin man für die erste Lektion lesen muss. Ein Abschnitt zum Nachschlagen darf das Beispiel
um ein Stück erweitern: eingeleitet mit **Im Beispiel**, mit dem geänderten Code und der
Ausgabe aus dem Probelauf. Höchstens rund 450 Zeilen.

Ein Exkurs erklärt einen Begriff vollständig genug, dass er später nicht korrigiert werden
muss. "Ein dbt-Modell ist eine Datei mit einem `SELECT`" ist zu kurz, wenn zum dbt-Modell
auch Konfiguration, Tests und Abhängigkeiten gehören.

| Abschnitt | Inhalt |
|---|---|
| Wozu | das Problem, das das Programm löst, als Tabelle: ohne und mit |
| Die Idee | das Konzept in drei bis fünf Sätzen oder Punkten, höchstens eine Grafik |
| Ein Beispiel | so klein, dass man es ganz liest. Die Ausgabe stammt aus einem eigenen Probelauf. |
| Begriffe | eine Tabelle: Begriff, Bedeutung |
| Gut zu wissen | bei Bedarf, höchstens drei Punkte |
| Weiterlesen | höchstens sechs Quellen, je mit einem Satz, was man dort findet. Zuerst die Dokumentation des Herstellers. |

Die Lektion verlinkt den Exkurs in "Worum es geht" und an der Stelle, an der das Programm
zum ersten Mal gebraucht wird. Das README nennt alle Exkurse.

## 2. Aufbau eines Schritts

Die Blöcke stehen immer in dieser Reihenfolge und heissen immer gleich. Blöcke mit dem
Vermerk "bei Bedarf" fallen weg, wenn sie nichts zu sagen haben.

| Block | Form | Inhalt |
|---|---|---|
| **In diesem Schritt** | Kasten `[!NOTE]` | drei Zeilen: **Ziel**, **Du machst**, und bei Bedarf **Wartezeit** |
| **Ausgangslage** | Absatz, bei Bedarf | was im Betrieb passiert ist, wenn der Schritt etwas nachstellt |
| Warnung | Kasten `[!WARNING]`, bei Bedarf | nur wenn der Schritt absichtlich etwas kaputt macht oder löscht |
| Abbau | Kasten `[!CAUTION]`, bei Bedarf | nur im Schritt, der abbaut, was sonst weiter kostet. Er steht an der Stelle der Warnung und ersetzt sie. |
| **Prompt** | Codeblock `text` | was in Claude Code eingefügt wird. Mehrere Prompts heissen "Prompt 1: Thema". |
| **Befehle** | Codeblock `bash` | was Claude Code auf den Prompt hin ausführt, als Liste zum Vergleichen, mit Platzhaltern wie `daeng-KÜRZEL-XXXX`. Die Person tippt diese Befehle nicht. |
| **Selbst tippen** | ein Satz, dann Codeblock `bash`, bei Bedarf | was die Person selbst eintippt, weil Claude Code es nicht ausführen darf oder soll. Der Satz nennt das Terminal und den Grund. |
| **Während du wartest** | ein Absatz, bei Bedarf | direkt nach dem Befehl, der die Wartezeit auslöst. Was man in dieser Zeit in der Console ansieht. |
| **Im Output von Claude Code** | Liste | **Muss vorkommen**, **Darf abweichen**, **Stopp, wenn** |
| **Selbst prüfen** | Kasten `[!IMPORTANT]` mit Checkliste | immer der letzte Block vor der Einordnung |
| **Einordnung** | kurze Prosa, bei Bedarf | eine Einsicht, zwei bis sechs Sätze. Vertiefung in `<details>`. |

Vorlage:

````markdown
## 5. Vorfall 1: die Diagnose

> [!NOTE]
> **In diesem Schritt**
> - **Ziel:** ...
> - **Du machst:** ...
> - **Wartezeit:** ...

**Prompt**

```text
...
```

**Befehle**

```bash
...
```

**Im Output von Claude Code**

- **Muss vorkommen:** ...
- **Darf abweichen:** ...
- **Stopp, wenn:** ...

> [!IMPORTANT]
> **Selbst prüfen**
> - [ ] [BigQuery](https://console.cloud.google.com/bigquery) → `ops` → `incidents`: 19
>   Spalten, 0 Zeilen.

**Einordnung**

...
````

### Befehle und Selbst tippen

Einen Befehl führt entweder Claude Code aus oder die Person. Der Titel über dem Codeblock
sagt, welcher Fall vorliegt. Ohne diese Trennung tippt jemand ab, was Claude Code schon
ausführt, oder wartet auf Claude Code, wo er selbst tippen muss.

| | **Befehle** | **Selbst tippen** |
|---|---|---|
| Wer führt aus | Claude Code, nach dem Prompt und der Freigabe | die Person, in einem eigenen Terminal |
| Wozu der Block dasteht | zum Vergleichen mit dem, was Claude Code vorschlägt | zum Abtippen oder Kopieren |
| Wann | der Normalfall | Löschen, Befehle, die lange laufen, und Eingriffe, die Claude Code laut `CLAUDE.md` nicht macht |
| Was darauf folgt | **Im Output von Claude Code** | was das Terminal zeigt, als Satz oder als Tabelle |

- Jeder Codeblock `bash` in einem Schritt und in einer Übung steht unter einem der zwei Titel.
  Einen dritten Titel für Befehle gibt es nicht.
- **Selbst tippen** steht dort, wo der Befehl im Ablauf an der Reihe ist, auch vor dem Prompt.
  Der erste Satz nennt das Terminal und den Grund, warum Claude Code den Befehl nicht ausführt.
- Kein Prompt verlangt einen Befehl, der unter **Selbst tippen** steht.
- Sperrt der Auto-Modus einen Befehl aus **Befehle**, bleibt er unter **Befehle**. Der Fall
  steht unter **Darf abweichen**, mit dem Hinweis auf die `!`-Zeile, die Claude Code anbietet.
- Eine Lektion mit **Selbst tippen** nennt in "Bevor es losgeht" alle Stellen in einer Tabelle:
  Schritt, Befehl, Grund. Lektion 5 ist die Vorlage.
- In "Bevor es losgeht" läuft Claude Code noch nicht. Die Befehle dort tippt die Person. Die
  Blöcke haben keinen Titel, ein Satz am Anfang des Abschnitts sagt es.

### Im Output von Claude Code

Claude Code schreibt viel, und jede Sitzung formuliert anders. Der Block nennt darum, woran
man sich festhalten kann.

- **Muss vorkommen:** zwei bis vier Dinge, die beweisen, dass der Prompt gewirkt hat. Am
  besten wörtliche Zeichenketten aus der Ausgabe der Befehle (`SELFTEST ... OK`, `FAILED`,
  `WRITE_APPEND`), denn die ändern sich nicht von Sitzung zu Sitzung. Sie stammen aus einem
  eigenen Testlauf und werden nicht erfunden.
- **Darf abweichen:** was je nach Lauf anders ausfällt und trotzdem in Ordnung ist. Der Fall,
  der eine Wiederholung braucht, steht hier mit der Anweisung, was zu tun ist.
- **Stopp, wenn:** woran man erkennt, dass Claude Code den Auftrag verlässt: ein Befehl, der
  nicht in der Liste steht, eine Rolle zu viel, eine Datei, die nicht geändert werden soll.

Fehlt das Protokoll eines Testlaufs, nennt **Muss vorkommen** nur, was der Code, die
Spezifikation und ein fester Datenstand garantieren: eine Logzeile, die der Code wörtlich
schreibt, die Dateinamen aus der Spezifikation, die Zeilenzahl eines abgeschlossenen Monats.
Werte, die ein Sprachmodell von Lauf zu Lauf anders liefern kann, stehen unter
**Darf abweichen**, mit dem Wert aus dem letzten Testlauf. Der Commit sagt, dass die Hinweise
ohne Protokoll entstanden sind.

Fragt ein Prompt nach Erklärungen, ist der Block eine Tabelle: Frage, erwartete Antwort.
Untersucht die Lektion die Ausgabe eines anderen Programms, bekommt diese einen eigenen Block
mit eigenem Namen, in Lektion 4 "In der Diagnose des Agenten".

### Selbst prüfen

Claude Code fasst zusammen, und eine Zusammenfassung kann falsch sein. Jeder Schritt endet
darum mit dem, was man mit eigenen Augen sieht.

- Jeder Punkt ist ein Kästchen `- [ ]` und nennt den Ort und das, was dort zu sehen ist:
  Link zur Console, Pfad mit `→`, dann der Befund.
- Der Block ersetzt die früheren Zeilen "Console:" und "Checkpoint:". Es gibt pro Schritt nur
  diese eine Stelle für Kontrollen.
- Gibt es in der Console nichts zu sehen, prüft die Liste etwas im Repo oder im Ergebnis. Der
  Satz "Console: noch nichts" entfällt.
- Ein Handgriff in der Console wird einmal erklärt, beim ersten Vorkommen. Danach steht
  "wie in Schritt 5".

## 3. Kästen

GitHub kennt fünf Kästen mit festen englischen Titeln. Der deutsche Titel steht fett in der
ersten Zeile. Jeder Kasten hat genau eine Aufgabe.

| Kasten | Titel in der ersten Zeile | Aufgabe |
|---|---|---|
| `[!NOTE]` | **In diesem Schritt**, **Am Ende dieser Lektion** | Orientierung |
| `[!IMPORTANT]` | **Selbst prüfen** | Kontrolle von Hand |
| `[!WARNING]` | **Ab hier geht absichtlich etwas kaputt.** | absichtliche Störung, Löschen |
| `[!CAUTION]` | **Diese Lektion braucht einen Abbau.**, **Hier baust du ab.** | Kosten, die weiterlaufen, und der Schritt, der sie beendet |
| `[!TIP]` | | nicht verwendet |

Pro Schritt stehen höchstens zwei Kästen, dazu bei Bedarf die Warnung oder der Abbau. Mehr
Kästen heben nichts mehr hervor.

Der rote Kasten `[!CAUTION]` ist für Lektionen, die etwas starten, das weiter kostet, bis man
es abbaut. Er steht genau zweimal:

1. ganz oben, vor "Am Ende dieser Lektion", mit dem Preis und einem Link auf den Schritt, der
   abbaut. Der Preis steht nur hier, damit eine Korrektur eine Stelle trifft.
2. in diesem Schritt, an der Stelle der Warnung. Er sagt, was zerstört wird und woran man
   erkennt, dass der Abbau fertig ist.

Sonst kommt Rot in einer Lektion nicht vor.

`<details>` ist für alles, was man zum Durcharbeiten nicht braucht: die Begründung hinter
einem Befehl, den Vergleich mit einer früheren Lektion, Antworten zu Übungen, einen Prompt
für einen Sonderfall. Die Zusammenfassung ist eine Frage oder nennt den Sonderfall.

## 4. Tabellen, Listen, Grafiken

Zuerst die Form wählen, dann schreiben.

| Der Inhalt ist | Form |
|---|---|
| eine Aufzählung ab drei gleichartigen Dingen | Liste |
| eine Reihenfolge | nummerierte Liste |
| Dinge mit denselben Eigenschaften (Rolle, wofür, wo) | Tabelle |
| ein Vergleich (vorher und nachher, Funktion und Agent) | Tabelle mit einer Spalte pro Seite |
| ein zeitlicher Ablauf mit Wartezeiten | Tabelle: Wann, Was passiert, Wo du es siehst |
| erwartete Werte in einem Ergebnis | Tabelle: Spalte, erwarteter Wert |
| eine Begründung, eine Einsicht | Prosa |

Regeln für Grafiken:

- Eine Grafik zeigt eine Beziehung, die eine Tabelle nicht zeigt: einen Fluss, einen Loop,
  eine Grenze. Drei Textkästen nebeneinander sind eine Tabelle.
- In der Grafik stehen Beschriftungen und keine Sätze. Was erklärt werden muss, steht im Text
  oder in einer Tabelle daneben.
- Jede Grafik arbeitet mit dem konkreten Beispiel der Lektion, mit echten Namen und Zahlen.
- Ein Pfeil pro Beziehung. Die Beschriftung sitzt am Pfeil.
- Dieselbe Sache heisst in der Grafik wie im Text und im Code.
- Zuerst Mermaid, weil GitHub es darstellt und jeder es ändern kann. Ein SVG nur, wenn die
  Anordnung selbst die Aussage trägt. Dann liegt das erzeugende Skript in `docs/img/`.
- Höchstens zwölf Knoten. Wird es mehr, sind es zwei Grafiken.

## 5. Sprache

Der Text gibt Anweisungen und erklärt. Er argumentiert nicht wie ein Essay und sucht keine
Pointen.

| Regel | So nicht | Sondern |
|---|---|---|
| Ein Satz hat ein Verb und eine Aussage. | Der Agent sucht. Acht Minuten. Daten löschen nie. | Der Agent braucht dafür rund acht Minuten. |
| Sagen, was ist. Ein Gegensatz steht nur dort, wo eine Verwechslung droht. | Das Modell hat sie nicht erschlossen, es hat sie gelesen. | Die Ursache steht im Audit-Log. Der Agent musste sie nicht ableiten. |
| Keine Pointe am Ende des Absatzes. | Das ist der Nachweis. Das ist der Preis. Genau das ist der Punkt. | Den Satz streichen. Der Absatz endet mit seiner letzten Aussage. |
| Struktur zeigen, nicht ankündigen. | Zwei Dinge in diesem Schritt, nacheinander: zuerst ..., dann ... Drei Dinge daran. Erstens: | zwei Schritte, eine nummerierte Liste |
| Überschriften nennen ein Thema. | Der Nachweis, und was er kostet | Tool Calls und Kosten |
| Verben wörtlich nehmen. | wo die Grenze steht, Aufruf 1 trägt 5 KB, wo es abgebogen ist | wo der Zugriff endet, der erste Aufruf schickt 5 KB mit |
| Ausformulieren statt verdichten. | Die vorigen Scan-Läufe haben bestanden. In den Schlüssen: ... | Die früheren Scan-Läufe waren erfolgreich. Der Agent folgert daraus: ... |
| Die handelnde Person nennen. | Das führst du aus, nicht er. | Den Vorschlag setzt du selbst um, mit einem Befehl. |

Weiter gilt:

- Anrede mit du. Schweizer Schreibweise mit ss.
- Kein Strichpunkt. Wo einer stünde, steht ein Punkt oder ein Nebensatz mit weil, damit oder
  sodass. Zwei Hauptsätze werden nicht mit einem Komma verbunden, wenn der zweite den ersten
  begründet.
- Kein Komma vor "und", wenn danach nur ein Nachsatz folgt ("X, und warum Y").
- Höchstens ein Merksatz pro Schritt, und nur, wenn er etwas zusammenfasst, das vorher
  erklärt wurde.
- Wartezeiten der Cloud stehen im Text, weil man sie zum Planen braucht. Zeitvorgaben für
  einen Schritt stehen nicht im Text.
- Zahlen, die an mehreren Stellen vorkommen, stimmen überein. Vor dem Commit einmal alle
  Minuten, Zeilenzahlen und Kosten gegeneinander lesen.

## 6. Begriffe

Englische Fachbegriffe bleiben englisch, wenn man sie im Beruf so sagt oder wenn sie so im
Code, im Produkt oder in der Console stehen. Deutsche Wörter bleiben, wo sie üblich sind.
Übersetzt wird nichts, nur um zu übersetzen.

| Englisch bleibt | Deutsch bleibt |
|---|---|
| Tool, Tool Call, Loop, Instruction, Prompt, Token | Modell, Sprachmodell, Agent, Schema |
| View, Dataset, Job, Workflow, Execution, Scan, Build, Image | Tabelle, Spalte, Zeile, Abfrage, Partition |
| Deploy, deployen, Commit, Patch, Docstring, Override | Rolle, Regel, Schwelle, Berechtigung |
| Console, Service-Account, Audit-Log, Load-Job | Vorfall, Diagnose, Ursache, Vorschlag, Massnahme |
| Plan, State, Provider, Image-Tag, DAG, Task | Beschreibung, Ressource, Umgebung, Ablage, Abweichung, Lauf |
| | Fakt, Schlussfolgerung, Konfidenz, Kaltstart, Selbsttest, Qualitätsschranke |

- **Eine Sache hat einen Namen.** Er ist im Text, in der Grafik, im Code und in der Tabelle
  derselbe. Eine View übernimmt die Spaltennamen ihrer Tabelle.
- **Zwei Sachen haben zwei Namen.** Könnte ein Wort in einer Lektion zwei Sachen meinen,
  bekommt jede ihren eigenen Namen, und der Text hält ihn durch: Sprachmodell und dbt-Modell,
  Bahnlinie und Buslinie. Prompts, die schon getestet sind, bleiben wörtlich.
- **Bezeichner stehen in Codeschrift und genau wie im Code:** `facts`, `tool_calls`,
  `triage-sa`. Der Text spricht über die Spalte `inferences` und über Schlussfolgerungen,
  nicht über "Schlüsse".
- **Namen aus der Console stehen so, wie die Console sie zeigt,** bei deutscher Oberfläche
  mit dem englischen Namen in Klammern: Freigabe (englisch Sharing).
- **Zusammensetzungen mit Bindestrich:** BigQuery-Tool, Tool-Antwort, `triage`-Execution.
- Was ein Programm ausgibt, wird wörtlich zitiert. Ändert sich die Ausgabe im Code, ändert
  sich das Zitat im Text.

## 7. Form der Datei

- Fliesstext, Prompts und Befehle hart umbrechen, bei 96 Zeichen. Tabellenzeilen und Zeilen
  in SQL dürfen länger sein.
- Links zur Console stehen im Text, als Markdown-Link auf das Produkt, danach der Pfad mit
  `→`.
- Prompts sind Aufträge mit Anforderungen. Fertiger Code steht nicht im Prompt.
- Platzhalter in Befehlen: `daeng-KÜRZEL-XXXX`, `EXECUTION-ID`, `PROJEKT-ID`.
- Dateien, die Lektion 1 und 2 benutzen, werden nicht geändert. Neues kommt in neuen Dateien
  dazu. Die Ausnahme sind die Regeldateien `CLAUDE.md` und `.claude/settings.json`, die pro
  Lektion einen Abschnitt bekommen.

## 8. Prüfliste vor dem Commit

- [ ] Jeder Schritt hat **In diesem Schritt** und **Selbst prüfen**, in dieser Schreibweise.
- [ ] Jeder Prompt hat einen Block **Im Output von Claude Code**.
- [ ] Kein Absatz hat mehr als etwa 90 Wörter. Ein längerer Absatz ist eine Liste oder eine
  Tabelle, die noch niemand gebaut hat.
- [ ] Kein Strichpunkt im Text: `grep -n ';' docs/LEKTION-N.md` zeigt nur Code.
- [ ] Keine Muster aus Abschnitt 5:
  `grep -nE 'Dinge|Erstens|Das ist der |Das ist die |, und (was|wo|warum) ' docs/LEKTION-N.md`
- [ ] Jeder Begriff aus Abschnitt 6 ist einheitlich, und kein Wort steht für zwei Sachen.
  Bezeichner im Text stimmen mit dem Code überein.
- [ ] Jeder Codeblock `bash` in einem Schritt und in einer Übung steht unter **Befehle** oder
  unter **Selbst tippen**. Unter **Befehle** steht nichts, was die Person tippen muss.
- [ ] Jeder Befehl in **Befehle** und in **Selbst tippen** wurde in einem Testlauf ausgeführt.
  Was nach dem letzten Testlauf geändert wurde, ist im Commit genannt.
- [ ] Alle Mermaid-Diagramme werden auf GitHub dargestellt.
- [ ] Die Schrittnummern in der Karte, im Ablauf und in "Wenn etwas schiefgeht" stimmen.
- [ ] Startet die Lektion etwas, das weiter kostet, steht ganz oben der rote Kasten mit dem
  Preis und einem Link auf den Schritt, der abbaut, und dieser Schritt hat den zweiten roten
  Kasten. Der Link führt zur richtigen Überschrift.
