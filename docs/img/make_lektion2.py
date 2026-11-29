"""Erzeugt das SVG für Lektion 2. Aufruf im Ordner docs/img: python3 make_lektion2.py

Regel für Grafiken (.github/STIL.md): Beschriftungen, keine Sätze. Was erklärt werden muss,
steht im Text oder in einer Tabelle neben der Grafik. Alle Werte gelten für die Version 20261017
und den Dienst mit der service_id TA+rJ, einen Dienst der Linie 1. Sie stammen aus einer Abfrage auf die Partition 20261017 von
raw, gerechnet wie referenz/transform, und stehen auch in docs/LEKTION-2.md. Wer hier eine Zahl
ändert, ändert sie dort."""

from make_lektion3 import GREEN, ORANGE, arrow, panel
from make_lektion4 import BLUE, BLUEFILL, GREY, INK, LINE, frame, text

ORANGEFILL = "#fff1e5"
DAYS = ["Sa", "So", "Mo", "Di", "Mi", "Do", "Fr"] * 2   # 17. bis 30. Oktober 2026
X0, CW = 322, 48                                          # linker Rand und Breite einer Tageszelle


def cell(i, y, fill, stroke, label=None, color=INK):
    """Eine Tageszelle im Fenster, i von 0 (17.10.) bis 13 (30.10.)."""
    x = X0 + i * CW + 3
    out = f'<rect x="{x}" y="{y}" width="{CW - 6}" height="34" rx="4" fill="{fill}" stroke="{stroke}"/>'
    if label:
        out += "\n" + text(x + (CW - 6) / 2, y + 23, label, 16, "middle", 700, fill=color)
    return out


# Der Fall: Kalender und Ausnahmen eines Dienstes ergeben seine Fahrtage ---------------------------
def fahrtage():
    b = []
    y1, y2, y3 = 128, 226, 324
    sundays = (1, 8)          # So 18.10. und So 25.10.
    b.append(text(X0, 74, "Dienst mit der service_id TA+rJ · Fenster: 14 Tage ab der Version 20261017", 12.5, weight=700))
    for i, day in enumerate(DAYS):
        cx = X0 + i * CW + CW / 2
        b.append(text(cx, 98, day, 12, "middle", 700, fill=INK if i in sundays else GREY))
        b.append(text(cx, 114, f"{17 + i}.10.", 10.5, "middle", mono=True, fill=GREY))
    for i in range(14):
        # Kalender: jeden Sonntag
        b.append(cell(i, y1, BLUEFILL if i in sundays else "#ffffff", BLUE if i in sundays else LINE))
        # Ausnahmen: am 18.10. fällt der Dienst aus
        b.append(cell(i, y2, ORANGEFILL, ORANGE, "−", ORANGE) if i == 1 else cell(i, y2, "#ffffff", LINE))
        # Fahrtage: es bleibt der 25.10.
        b.append(cell(i, y3, INK if i == 8 else "#ffffff", INK if i == 8 else LINE))
    b.append(panel(30, y1 - 22, 250, 68, "Kalender", "stg_calendar", stroke=BLUE, sw=1.5, head=False))
    b.append(text(44, y1 + 30, "sunday = true", 11.5, mono=True, fill=BLUE))
    b.append(text(266, y1 + 30, "bis 12.12.2026", 11.5, "end", mono=True, fill=GREY))
    b.append(panel(30, y2 - 22, 250, 68, "Ausnahmen", "stg_calendar_dates", stroke=ORANGE, sw=1.5,
                   head=False))
    b.append(text(44, y2 + 30, "2026-10-18", 11.5, mono=True, fill=ORANGE))
    b.append(text(266, y2 + 30, "exception_type 2", 11.5, "end", mono=True, fill=ORANGE))
    b.append(panel(30, y3 - 22, 250, 68, "Fahrtage", "int_service_dates", stroke=INK, sw=1.5, head=False))
    b.append(text(44, y3 + 30, "2026-10-25", 11.5, mono=True))
    b.append(text(266, y3 + 30, "1 Zeile", 11.5, "end", mono=True, fill=GREY))
    for y in (y1, y2, y3):
        b.append(arrow(282, y + 17, X0 - 2, y + 17))
    b.append(text(155, y1 + 64, "zuerst der Kalender: jeden Sonntag", 11.5, "middle", fill=GREY))
    b.append(text(155, y2 + 64, "dann die Ausnahme: Typ 2 fällt weg", 11.5, "middle", fill=GREY))
    # Antwort: die zwei Sonntage der Linie 1 im Mart
    ax = X0 + 7 * CW
    b.append(arrow(ax, y3 + 40, ax, y3 + 78, color=INK))
    b.append(text(ax + 12, y3 + 64, "233 Fahrten der Linie 1 gehören zu TA+rJ", 12))
    b.append(panel(X0, y3 + 80, 672, 98, "Antwort", "marts.trips_per_route_day", stroke=GREEN, sw=1.5,
                   head=False))
    b.append(text(X0 + 14, y3 + 80 + 56, "2026-10-18  Sunday  Linie 1  n_trips 266", 12.5, mono=True))
    b.append(text(X0 + 14, y3 + 80 + 80, "2026-10-25  Sunday  Linie 1  n_trips 382", 12.5, mono=True))
    b.append(text(X0 + 658, y3 + 80 + 56, "ohne TA+rJ", 12.5, "end", mono=True, fill=GREY))
    b.append(text(X0 + 658, y3 + 80 + 80, "233 davon mit TA+rJ", 12.5, "end", mono=True, fill=GREEN,
                  weight=700))
    b.append(text(30, y3 + 136, "TA+rJ hat im ganzen Jahr", 11.5, fill=GREY))
    b.append(text(30, y3 + 152, "51 Ausnahmen, eine im Fenster.", 11.5, fill=GREY))
    return frame(530, "Vom Kalender zu den Fahrtagen: ein Dienst der Linie 1",
                 "Der Dienst mit der service_id TA+rJ fährt laut Kalender jeden Sonntag bis zum "
                 "12. Dezember 2026. Im Fenster vom 17. bis 30. Oktober 2026 liegen zwei Sonntage, der "
                 "18. und der 25. Oktober. Eine Ausnahme vom Typ 2 nimmt den 18. Oktober heraus. Es "
                 "bleibt ein Fahrtag, der 25. Oktober. 233 Fahrten der Linie 1 gehören zu diesem "
                 "Dienst. Der Mart zeigt für die Linie 1 am 18. Oktober 266 Fahrten und am 25. Oktober "
                 "382, davon 233 mit TA+rJ.",
                 "\n".join(b))


if __name__ == "__main__":
    open("lektion-2-fall-fahrtage.svg", "w", encoding="utf-8").write(fahrtage())
    print("ok")
