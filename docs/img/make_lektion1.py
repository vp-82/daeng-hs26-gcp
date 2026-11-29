"""Erzeugt das SVG für Lektion 1. Aufruf im Ordner docs/img: python3 make_lektion1.py

Regel für Grafiken (.github/STIL.md): Beschriftungen, keine Sätze. Was erklärt werden muss,
steht im Text oder in einer Tabelle neben der Grafik. Die Zeilenzahlen gelten für die Versionen
20261014 und 20261017 und stehen auch in docs/LEKTION-1.md und docs/LEKTION-2.md. Wer hier eine
Zahl ändert, ändert sie dort."""

from make_lektion3 import GREEN, GREENFILL, arrow, panel
from make_lektion4 import BLUE, BLUEFILL, FILL, GREY, INK, LINE, MONO, SANS, frame, text


def partition(x, y, w, name, rows, color, fill, dash=False):
    """Eine Partition als Zeile: links der Name, rechts die Zeilenzahl. dash=True: gibt es nicht."""
    d = ' stroke-dasharray="5 4"' if dash else ""
    return "\n".join([
        f'<rect x="{x}" y="{y}" width="{w}" height="38" rx="5" fill="{fill}" stroke="{color}" '
        f'stroke-width="1.5"{d}/>',
        text(x + 12, y + 24, name, 12.5, mono=True, weight=700, fill=color),
        text(x + w - 12, y + 24, rows, 12.5, "end", mono=True, fill=GREY if dash else INK),
    ])


# raw.trips nach drei Läufen: ersetzt, nicht angehängt, und eine zweite Version daneben ----------
def partitionen():
    b = []
    xs, w, y, h = (30, 382, 734), 280, 66, 214
    heads = (("nach Lauf 1", "Schritt 5"), ("nach Lauf 2", "Schritt 7b"),
             ("nach Lauf 3", "Lektion 2, Schritt 1"))
    for x, (title, step) in zip(xs, heads):
        b.append(panel(x, y, w, h, title, step, head=False))
        b.append(text(x + 14, y + 56, "raw.trips", 12.5, mono=True, weight=700))
        b.append(text(x + w - 14, y + 56, "eine Partition pro Version", 11.5, "end", fill=GREY))
    # Lauf 1
    b.append(partition(xs[0] + 14, y + 70, w - 28, "20261017", "2 601 990 Zeilen", BLUE, BLUEFILL))
    b.append(text(xs[0] + 14, y + 180, "Lauf 1 lädt die Version 20261017.", 12))
    b.append(text(xs[0] + 14, y + 198, "Der Load-Job schreibt in trips$20261017.", 12))
    # Lauf 2
    b.append(partition(xs[1] + 14, y + 70, w - 28, "20261017", "2 601 990 Zeilen", BLUE, BLUEFILL))
    b.append(partition(xs[1] + 14, y + 118, w - 28, "angehängt:", "5 203 980 Zeilen", GREY, "#ffffff",
                       dash=True))
    b.append(text(xs[1] + 14, y + 180, "Lauf 2 lädt dieselbe Version.", 12))
    b.append(text(xs[1] + 14, y + 198, "WRITE_TRUNCATE ersetzt die Partition.", 12))
    # Lauf 3
    b.append(partition(xs[2] + 14, y + 70, w - 28, "20261017", "2 601 990 Zeilen", BLUE, BLUEFILL))
    b.append(partition(xs[2] + 14, y + 118, w - 28, "20261014", "2 596 233 Zeilen", GREEN, GREENFILL))
    b.append(text(xs[2] + 14, y + 180, "Lauf 3 lädt die Vorversion 20261014.", 12))
    b.append(text(xs[2] + 14, y + 198, "Ihre Partition liegt daneben.", 12))
    # Pfeile zwischen den Kästen
    for x, label in ((xs[0] + w, "Lauf 2"), (xs[1] + w, "Lauf 3")):
        b.append(arrow(x + 8, y + 89, x + 64, y + 89))
        b.append(text(x + 36, y + 78, label, 12, "middle", 700))
    # Der Bucket verhält sich gleich
    b.append(f'<path d="M30 304 H1014" stroke="{LINE}" stroke-width="1.5"/>')
    b.append(
        f'<text x="30" y="328" font-family="{SANS}" font-size="12.5" fill="{INK}">'
        f'<tspan font-weight="700">Im Bucket dasselbe:</tspan>'
        f'<tspan dx="8" font-family="{MONO}" fill="{BLUE}">raw/gtfs/version=20261017/</tspan>'
        f'<tspan dx="6"> wird überschrieben,</tspan>'
        f'<tspan dx="8" font-family="{MONO}" fill="{GREEN}">raw/gtfs/version=20261014/</tspan>'
        f'<tspan dx="6"> kommt dazu.</tspan></text>')
    return frame(350, "Eine Partition pro Version: raw.trips nach drei Läufen",
                 "Lauf 1 in Schritt 5 lädt die Version 20261017 in die Partition 20261017, 2 601 990 "
                 "Zeilen. Lauf 2 in Schritt 7b lädt dieselbe Version nochmals. WRITE_TRUNCATE ersetzt "
                 "die Partition, es bleiben 2 601 990 Zeilen. Angehängt wären es 5 203 980. Lauf 3 in "
                 "Lektion 2, Schritt 1, lädt die Vorversion 20261014. Ihre Partition mit 2 596 233 "
                 "Zeilen liegt daneben. Im Bucket wird der Ordner version=20261017 überschrieben, der "
                 "Ordner version=20261014 kommt dazu.",
                 "\n".join(b))


if __name__ == "__main__":
    open("lektion-1-schritt-2-partitionen.svg", "w", encoding="utf-8").write(partitionen())
    print("ok")
