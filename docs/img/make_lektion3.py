"""Erzeugt die fünf SVGs für Lektion 3. Aufruf im Ordner docs/img: python3 make_lektion3.py

Regel für Grafiken (.github/STIL.md): Beschriftungen, keine Sätze. Was erklärt werden muss,
steht im Text oder in einer Tabelle neben der Grafik. Alle Zahlen gelten für den Oktober 2026
und stehen auch in docs/LEKTION-3.md. Wer hier eine Zahl ändert, ändert sie dort."""

import math

from make_lektion4 import BLUE, FILL, GREY, INK, LINE, MONO, SANS, W, frame, text

MUTED = "#57606a"
ORANGE, GREEN, PURPLE = "#bc4c00", "#1a7f37", "#8250df"
GREENFILL = "#dafbe1"


# Helfer ------------------------------------------------------------------------------------------
def arrow(x1, y1, x2, y2, color=GREY, width=2.5):
    """Pfeil mit Spitze. Die Linie endet kurz vor der Spitze, damit die Spitze spitz bleibt."""
    ang = math.atan2(y2 - y1, x2 - x1)
    s = 11
    p1 = (x2 - s * math.cos(ang - 0.4), y2 - s * math.sin(ang - 0.4))
    p2 = (x2 - s * math.cos(ang + 0.4), y2 - s * math.sin(ang + 0.4))
    bx, by = x2 - 8 * math.cos(ang), y2 - 8 * math.sin(ang)
    return (f'<path d="M{x1} {y1} L{bx:.1f} {by:.1f}" stroke="{color}" stroke-width="{width}"/>\n'
            f'<path d="M{x2} {y2} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" fill="{color}"/>')


def pieces(x, y, parts, size=13, anchor="start"):
    """Eine Zeile in Codeschrift aus Teilen (Text, Farbe, fett)."""
    spans = "".join(
        f'<tspan fill="{c}"' + (' font-weight="700"' if bold else "") + f'>{t}</tspan>'
        for t, c, bold in parts)
    return (f'<text x="{x}" y="{y}" font-family="{MONO}" font-size="{size}" text-anchor="{anchor}" '
            f'xml:space="preserve">{spans}</text>')


def panel(x, y, w, h, title, ident=None, stroke=LINE, sw=1, head=True):
    """Kasten mit Titelzeile. head=True: grauer Kopf wie in den Grafiken von Lektion 4."""
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="#ffffff" stroke="{stroke}" '
           f'stroke-width="{sw}"/>']
    if head:
        out.append(f'<path d="M{x} {y + 30} V{y + 6} a6 6 0 0 1 6 -6 H{x + w - 6} a6 6 0 0 1 6 6 V{y + 30} Z" '
                   f'fill="{FILL}" stroke="{LINE}"/>')
        out.append(text(x + 14, y + 20, title, 13.5, weight=700))
    else:
        out.append(text(x + 14, y + 22, title, 13, weight=700))
        out.append(f'<path d="M{x} {y + 32} H{x + w}" stroke="{LINE}"/>')
    if ident:
        out.append(text(x + w - 14, y + (20 if head else 22), ident, 11, "end", mono=True, fill=GREY))
    return "\n".join(out)


def page(h, title, desc, body):
    """Seite ohne äusseren Rahmen, für Grafiken aus mehreren Kästen."""
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" role="img" aria-labelledby="t d">
<title id="t">{title}</title>
<desc id="d">{desc}</desc>
<rect width="{W}" height="{h}" fill="#ffffff"/>
{body}
</svg>
'''


def marker(x, y, n, color):
    return (f'<circle cx="{x}" cy="{y}" r="10" fill="#ffffff" stroke="{color}" stroke-width="2"/>\n'
            + text(x, y + 4.5, str(n), 12.5, "middle", 700, fill=color))


# Der Fall, Grafik 1: die Lage --------------------------------------------------------------------
def fall_lage():
    b = []

    def station(x, y, name, dx=0, dy=-12, anchor="middle", bold=False):
        return (f'<rect x="{x - 5}" y="{y - 5}" width="10" height="10" fill="{INK}"/>\n'
                + text(x + dx, y + dy, name, 12, anchor, 700 if bold else 400))

    def busstop(x, y):
        return f'<circle cx="{x}" cy="{y}" r="5" fill="{GREEN}"/>'

    def line(p, q, color=GREY, w=2.5, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        return (f'<path d="M{p[0]} {p[1]} L{q[0]} {q[1]}" stroke="{color}" stroke-width="{w}" '
                f'stroke-linecap="round"{d}/>')

    # Legende
    b.append(f'<rect x="30" y="64" width="10" height="10" fill="{INK}"/>')
    b.append(text(46, 73, "Bahnhof", 11.5, fill=MUTED))
    b.append(busstop(112, 69))
    b.append(text(122, 73, "Bus-Haltestelle der vbl", 11.5, fill=MUTED))
    b.append(f'<path d="M262 69 H292" stroke="{MUTED}" stroke-width="6" stroke-linecap="round"/>')
    b.append(text(300, 73, "gestörter Abschnitt", 11.5, fill=MUTED))

    olten, aarau, rupperswil = (80, 132), (300, 132), (440, 132)
    sursee, sempach, emmenbruecke, luzern = (125, 215), (172, 292), (238, 374), (300, 428)
    meggen, immensee = (432, 396), (640, 341)

    # Gebiet der vbl
    b.append(f'<rect x="168" y="350" width="428" height="152" rx="28" fill="{GREENFILL}" stroke="{GREEN}" '
             f'stroke-dasharray="6 5"/>')
    b.append(text(382, 522, "Gebiet der vbl: neun Bahnhöfe in der Seed-Tabelle", 12, "middle", 700,
                  fill=GREEN))

    # Bahnlinien
    for p, q in ((olten, aarau), (olten, sursee), (sempach, emmenbruecke), (emmenbruecke, luzern),
                 (luzern, meggen)):
        b.append(line(p, q))
    b.append(line(rupperswil, (520, 132), dash="3 5"))
    b.append(text(528, 136, "Richtung Zürich", 11.5, fill=GREY))
    b.append(line(immensee, (692, 327), dash="3 5"))
    b.append(text(704, 310, "Richtung Arth-Goldau", 11.5, "end", fill=GREY))

    # Drei gestörte Abschnitte
    b.append(line(meggen, immensee, ORANGE, 7))
    b.append(line(sursee, sempach, BLUE, 7))
    b.append(line(aarau, rupperswil, MUTED, 7))
    b.append(marker(556, 386, 1, ORANGE))
    b.append(marker(172, 246, 2, BLUE))
    b.append(marker(370, 110, 3, MUTED))

    # Bahnhöfe
    b.append(station(*olten, "Olten"))
    b.append(station(*aarau, "Aarau", dy=22))
    b.append(station(*rupperswil, "Rupperswil", dy=22))
    b.append(station(*sursee, "Sursee", dx=-12, dy=4, anchor="end"))
    b.append(station(*sempach, "Sempach-Neuenkirch", dx=-12, dy=4, anchor="end"))
    b.append(station(*emmenbruecke, "Emmenbrücke", dx=12, dy=-2, anchor="start"))
    b.append(station(*luzern, "Luzern", dx=-12, dy=4, anchor="end", bold=True))
    b.append(station(*meggen, "Meggen", dx=-4, dy=-13, anchor="end", bold=True))
    b.append(station(*immensee, "Immensee", dy=24))

    # Bus-Haltestellen
    b.append(f'<path d="M{luzern[0]} {luzern[1]} L318 458" stroke="{GREEN}" stroke-width="1.5" '
             f'stroke-dasharray="2 3"/>')
    b.append(busstop(318, 458))
    b.append(text(330, 456, "Luzern, Bahnhof", 11.5, mono=True, fill=GREEN))
    b.append(text(330, 472, "26 Buslinien", 11.5, fill=GREEN))
    b.append(f'<path d="M{meggen[0]} {meggen[1]} L446 424" stroke="{GREEN}" stroke-width="1.5" '
             f'stroke-dasharray="2 3"/>')
    b.append(busstop(446, 424))
    b.append(text(458, 424, "Meggen, Kreuz", 11.5, mono=True, fill=GREEN))
    b.append(text(458, 440, "Buslinien 24, 25, 27, N3", 11.5, fill=GREEN))

    # Drei Meldungen, drei Stufen
    def card(y, n, color, title, when, why, level, count):
        x, w, h = 724, 290, 128
        out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="#ffffff" stroke="{color}" '
               f'stroke-width="2"/>']
        out.append(marker(x + 22, y + 24, n, color))
        out.append(text(x + 40, y + 29, title, 13, weight=700))
        out.append(text(x + 40, y + 47, when, 11.5, mono=True, fill=MUTED))
        out.append(text(x + 16, y + 72, why, 12))
        out.append(text(x + 16, y + 100, level, 17, weight=700, fill=color))
        out.append(text(x + w - 16, y + 100, count, 11.5, "end", fill=MUTED))
        out.append(text(x + w - 16, y + 115, "im Oktober 2026", 11.5, "end", fill=MUTED))
        return "\n".join(out)

    b.append(card(62, 1, ORANGE, "Meggen - Immensee", "27.10.  04:32 - 07:30",
                  "Bahnhof im Abschnitt: Meggen", "Ersatzverkehr prüfen", "4 Meldungen"))
    b.append(card(204, 2, BLUE, "Sursee - Sempach-Neuenkirch", "13.10.  09:53 - 13:00",
                  "Bahnlinie Olten - Luzern endet im Gebiet", "Planungshinweis", "13 Meldungen"))
    b.append(card(346, 3, MUTED, "Aarau - Rupperswil", "23.10.  19:52 - 23:00",
                  "Luzern nur als Umleitung genannt", "keine", "2 Meldungen"))
    b.append(text(869, 500, "321 Meldungen im Oktober 2026", 11.5, "middle", fill=MUTED))
    b.append(text(869, 516, "19 nennen einen Bahnhof aus dem Gebiet", 11.5, "middle", fill=MUTED))
    return frame(546, "Der Fall: drei Meldungen der SBB und ihre Stufe",
                 "Schematische Karte der Bahnlinien um Luzern. Das Gebiet der Verkehrsbetriebe Luzern (vbl) "
                 "umfasst neun Bahnhöfe aus der Seed-Tabelle, darunter Luzern, Emmenbrücke und Meggen. Drei "
                 "gestörte Abschnitte aus dem Oktober 2026: Meggen - Immensee liegt mit dem Bahnhof Meggen im "
                 "Gebiet und bekommt die Stufe Ersatzverkehr prüfen, wie 4 Meldungen im Oktober. Sursee - "
                 "Sempach-Neuenkirch liegt ausserhalb, die Bahnlinie Olten - Luzern endet im Gebiet, Stufe "
                 "Planungshinweis, wie 13 Meldungen. Aarau - Rupperswil nennt Luzern nur als Umleitung, Stufe "
                 "keine, wie 2 Meldungen. An der Bus-Haltestelle Meggen, Kreuz halten die Buslinien 24, 25, "
                 "27 und N3, an Luzern, Bahnhof 26 Buslinien.", "\n".join(b))


# Der Fall, Grafik 2: der Weg einer Meldung -------------------------------------------------------
def fall_weg():
    b = []

    # Spalte 1: drei Quellen
    b.append(panel(30, 66, 304, 124, "Meldung der SBB", "raw.alerts", INK, 1, head=False))
    for i, (s, c) in enumerate((('"Interrupted train service on the', INK),
                                ('Luzern - Arth-Goldau line between', INK),
                                ('Meggen and Immensee. …"', INK),
                                ('27.10.2026 04:32 - 07:30', MUTED))):
        b.append(text(44, 119 + 18 * i, s, 11.5, mono=True, fill=c))
    b.append(panel(30, 250, 304, 76, "Seed-Tabelle", "vbl_bahnhoefe", GREEN, 2, head=False))
    b.append(text(44, 304, "Meggen  →  Meggen, Kreuz", 12, mono=True, fill=GREEN, weight=700))
    b.append(text(44, 344, "von einem Menschen gepflegt", 11.5, fill=MUTED))
    b.append(panel(30, 366, 304, 76, "Fahrplan", "int_routes_per_stop", ORANGE, 2, head=False))
    b.append(text(44, 420, "Meggen, Kreuz: 24, 25, 27, N3", 12, mono=True, fill=ORANGE, weight=700))
    b.append(text(44, 460, "Buslinien an der Haltestelle, Fahrten pro Tag", 11.5, fill=MUTED))

    # Spalte 2: Fakten und Regel
    b.append(panel(424, 66, 300, 142, "Fakten", "int_alerts_extracted", PURPLE, 2, head=False))
    rows = (("effect", "Ausfall"), ("section_from", "Meggen"), ("section_to", "Immensee"),
            ("begin_at", "27.10. 04:32"), ("end_at", "27.10. 07:30"))
    for i, (k, v) in enumerate(rows):
        b.append(text(438, 119 + 18 * i, k, 11.5, mono=True, fill=GREY))
        b.append(text(548, 119 + 18 * i, v, 11.5, mono=True, fill=PURPLE, weight=700))
    b.append(text(738, 191, "Zeiten in Lokalzeit", 11.5, fill=MUTED))
    b.append(panel(424, 272, 300, 150, "Regel in SQL", "alert_decisions.sql", INK, 2, head=False))
    checks = (("Bahnhof im Abschnitt?", "ja, Meggen"), ("mindestens 30 Minuten?", "ja, 178"),
              ("Ausfall oder Ersatzverkehr?", "ja, Ausfall"))
    for i, (k, v) in enumerate(checks):
        y = 328 + 30 * i
        b.append(text(438, y, k, 12))
        b.append(text(710, y, v, 12, "end", weight=700))
        if i < 2:
            b.append(f'<path d="M438 {y + 11} H710" stroke="{LINE}"/>')

    # Spalte 3: Entscheidung
    b.append(panel(800, 272, 214, 150, "Entscheidung", None, ORANGE, 2, head=False))
    b.append(text(814, 322, "decision", 11, mono=True, fill=GREY))
    b.append(text(814, 342, "Ersatzverkehr prüfen", 15.5, weight=700, fill=ORANGE))
    b.append(text(814, 364, "reason", 11, mono=True, fill=GREY))
    b.append(pieces(814, 381, (("Ausfall", PURPLE, True), (" im Abschnitt,", INK, True)), 11))
    b.append(pieces(814, 396, (("4 Linien", ORANGE, True), (" an ", INK, True),
                               ("Meggen, Kreuz", GREEN, True), (",", INK, True)), 11))
    b.append(pieces(814, 411, (("3.0 h", PURPLE, True), (", ", INK, True),
                               ("ca. 30 Fahrten", ORANGE, True)), 11))

    # Pfeile
    b.append(arrow(334, 128, 422, 128, PURPLE))
    b.append(text(378, 114, "Sprachmodell", 11.5, "middle", 700, fill=PURPLE))
    b.append(text(378, 148, "liest", 11.5, "middle", 700, fill=PURPLE))
    b.append(arrow(574, 208, 574, 270, PURPLE))
    b.append(arrow(334, 288, 422, 326, GREEN))
    b.append(arrow(334, 404, 422, 374, ORANGE))
    b.append(arrow(724, 347, 798, 347, INK))
    b.append(text(761, 333, "Regel", 11.5, "middle", 700))
    b.append(text(761, 367, "entscheidet", 11.5, "middle", 700))
    return frame(486, "Der Fall: von der Meldung Meggen - Immensee zur Entscheidung",
                 "Das Sprachmodell liest den Text der Meldung und liefert Fakten als Spalten: effect Ausfall, "
                 "section_from Meggen, section_to Immensee, Beginn 04:32, Ende 07:30. Die Regel in SQL "
                 "verbindet die Fakten mit der Seed-Tabelle (Meggen gehört zu Meggen, Kreuz) und mit dem "
                 "Fahrplan (an Meggen, Kreuz halten die Buslinien 24, 25, 27 und N3). Der Bahnhof liegt im "
                 "Abschnitt, die Störung dauert 178 Minuten, die Auswirkung ist Ausfall. Die Regel vergibt "
                 "die Stufe Ersatzverkehr prüfen mit der Begründung: Ausfall im Abschnitt, 4 Linien an "
                 "Meggen, Kreuz, 3.0 h, ca. 30 Fahrten.", "\n".join(b))


# Schritt 4: was AI.GENERATE mit der Meldung macht ------------------------------------------------
def schritt_4():
    b = []
    b.append(panel(16, 16, 516, 432, "Meldung aus Schritt 1, eine Zeile in raw.alerts"))
    grey_fields = ('"link": "https://www.sbb.ch/en/plan/…?poiid=1269176",',
                   '"description": "27.10.2026 04:32 - 07:30Interrupted …",',
                   '"published": "2026-10-27T03:34:38+00:00",',
                   '"cause": null,',
                   '"startdatetime": "2026-10-27T04:32:00+00:00",',
                   '"enddatetime": "2026-10-27T07:30:00+00:00",',
                   '"dailyvaliditybegin": "00:00:00",',
                   '"dailyvalidityend": "23:59:00",',
                   '"type": "2",',
                   '"author": "SBB",')
    b.append(pieces(30, 70, (("{", INK, False),)))
    b.append(pieces(45.6, 89, (('"title": "Interrupted service: Meggen - Immensee",', INK, False),)))
    for i, s in enumerate(grey_fields):
        b.append(pieces(45.6, 108 + 19 * i, ((s, GREY, False),)))
    b.append(pieces(45.6, 298, (('"description_html":', INK, False),)))
    b.append(pieces(61.2, 317, (('"', INK, False), ("① 27.10.2026 04:32 - 07:30", BLUE, True),
                                ("&lt;br /&gt;&lt;br /&gt;", INK, False))))
    b.append(pieces(61.2, 336, (("② Interrupted train service", ORANGE, True),
                                (" on the Luzern -", INK, False))))
    b.append(pieces(61.2, 355, (("Arth-Goldau line ", INK, False),
                                ("③ between Meggen and Immensee", GREEN, True), (".&lt;br /&gt;", INK, False))))
    b.append(pieces(61.2, 374, (("This is due to ", INK, False),
                                ("④ exceptional construction work", PURPLE, True),
                                (".&lt;br /&gt;", INK, False))))
    b.append(pieces(61.2, 393, (("The restriction lasts until approx. 06:00.&lt;br /&gt;", INK, False),)))
    b.append(pieces(61.2, 412, (("Line S3 is affected.&lt;br /&gt; …\"", INK, False),)))
    b.append(pieces(30, 431, (("}", INK, False),)))

    b.append(text(584, 180, "AI.GENERATE", 12.5, "middle", 700, mono=True))
    b.append(arrow(542, 196, 628, 196, INK, 2))
    for i, s in enumerate(("Gemini liest", "title und", "description_html")):
        b.append(text(584, 218 + 15 * i, s, 11.5, "middle"))

    b.append(panel(636, 16, 392, 280, "Ergebnis: eine Zeile mit Spalten"))
    b.append(f'<text y="64" font-family="{SANS}" font-size="12" font-weight="700" fill="{GREY}">'
             f'<tspan x="676">Spalte</tspan><tspan x="788">Typ</tspan><tspan x="856">Wert</tspan></text>')
    rows = (("④", PURPLE, "cause", "STRING", "Bauarbeiten"), ("②", ORANGE, "effect", "STRING", "Ausfall"),
            ("③", GREEN, "section_from", "STRING", "Meggen"), ("③", GREEN, "section_to", "STRING", "Immensee"),
            ("①", BLUE, "begin", "STRING", "2026-10-27 04:32:00"),
            ("①", BLUE, "end", "STRING", "2026-10-27 07:30:00"),
            ("②", ORANGE, "severity", "INT64", "3"), ("", GREY, "status", "STRING", "leer"))
    for i, (num, color, col, typ, val) in enumerate(rows):
        y = 91 + 28 * i
        b.append(f'<path d="M636 {y - 19} H1028" stroke="{LINE}"/>')
        b.append(f'<text y="{y}" font-family="{MONO}" font-size="13">'
                 f'<tspan x="650" fill="{color}" font-weight="700">{num}</tspan>'
                 f'<tspan x="676" fill="{INK}">{col}</tspan><tspan x="788" fill="{GREY}">{typ}</tspan>'
                 f'<tspan x="856" fill="{color}" font-weight="700">{val}</tspan></text>')

    # Legende statt Sätzen
    b.append(text(650, 330, "① bis ④", 12, weight=700))
    b.append(text(716, 330, "Stelle im Text und Spalte, die daraus wird", 12))
    b.append(text(650, 352, "grau", 12, weight=700, fill=GREY))
    b.append(text(716, 352, "Felder, die nicht an das Sprachmodell gehen", 12))
    b.append(text(650, 374, "Typ", 12, weight=700))
    b.append(text(716, 374, "aus dem output_schema, wie die erlaubten Werte", 12))
    return page(464, "Was AI.GENERATE mit der Meldung aus Meggen macht",
                "Links die Meldung als JSON mit zwölf Feldern, davon gehen title und description_html an das "
                "Sprachmodell. Rechts die Zeile, die AI.GENERATE liefert: cause Bauarbeiten, effect Ausfall, "
                "section_from Meggen, section_to Immensee, begin 2026-10-27 04:32:00, end 2026-10-27 "
                "07:30:00, severity 3, status leer. Gleiche Nummer und Farbe verbinden die Stelle im Text "
                "mit der Spalte.", "\n".join(b))


# Schritt 5: der nächste Nachbar eines Bahnhofs ---------------------------------------------------
def schritt_5():
    b = []
    b.append(panel(16, 16, 484, 440, "Bahnhof Luzern Verkehrshaus: Stationen im Umkreis"))
    cx, cy, r = 258, 251, 150
    b.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{FILL}" stroke="{GREY}" stroke-width="1.5" '
             f'stroke-dasharray="6 5"/>')
    b.append(text(cx, cy - r - 9, "Umkreis von 200 m", 12.5, "middle", fill=GREY))
    # Distanzen massstäblich (150 px sind 200 m), Richtungen frei gewählt
    pts = ((155, 235, ORANGE, "① Luzern, Brüelstrasse", 0, -16, "middle", -19.3, -41.6, "start"),
           (163, 30, GREEN, "② Luzern, Verkehrshaus/Lido", -10, 24, "middle", 43.9, 49.6, "middle"),
           (166, 145, BLUE, "③ Luzern, Brüel", -4, 24, "middle", -61.0, 33.7, "end"))
    for meter, deg, color, label, ldx, ldy, lanchor, mdx, mdy, manchor in pts:
        px = cx + meter * r / 200 * math.cos(math.radians(deg))
        py = cy + meter * r / 200 * math.sin(math.radians(deg))
        b.append(f'<path d="M{cx} {cy} L{px:.1f} {py:.1f}" stroke="{color}" stroke-width="1.5"/>')
        b.append(text(round(cx + mdx, 1), round(cy + mdy, 1), f"{meter} m", 12.5, manchor, 700, fill=color))
        b.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="6" fill="{color}" stroke="#ffffff" stroke-width="1.5"/>')
        b.append(text(round(px + ldx, 1), round(py + ldy, 1), label, 12.5, lanchor, 700, fill=color))
    b.append(f'<circle cx="419" cy="138.3" r="6" fill="#ffffff" stroke="{GREY}" stroke-width="1.5"/>')
    b.append(text(433, 160.3, "weiter als 200 m:", 11.5, "middle", fill=GREY))
    b.append(text(433, 175.3, "nicht im Ergebnis", 11.5, "middle", fill=GREY))
    b.append(f'<rect x="{cx - 7}" y="{cy - 7}" width="14" height="14" fill="{INK}" stroke="#ffffff" '
             f'stroke-width="1.5"/>')
    b.append(text(cx + 14, cy - 8, "Bahnhof", 12.5, weight=700))
    b.append(text(cx + 14, cy + 8, "Luzern Verkehrshaus", 12.5, weight=700))
    b.append(text(30, 444, "Distanzen massstäblich, Richtungen frei gewählt", 11.5, fill=GREY))

    b.append(panel(516, 16, 512, 140, "Ergebnis der Abfrage: Stationen nach Distanz"))
    b.append(f'<text y="64" font-family="{SANS}" font-size="12" font-weight="700" fill="{GREY}">'
             f'<tspan x="530">Rang</tspan><tspan x="578">Station</tspan><tspan x="802">Meter</tspan></text>')
    rows = (("①", ORANGE, "Luzern, Brüelstrasse", "155", "am nächsten"),
            ("②", GREEN, "Luzern, Verkehrshaus/Lido", "163", "in der Seed-Tabelle"),
            ("③", BLUE, "Luzern, Brüel", "166", ""))
    for i, (num, color, name, meter, note) in enumerate(rows):
        y = 91 + 28 * i
        b.append(f'<path d="M516 {y - 19} H1028" stroke="{LINE}"/>')
        b.append(f'<text y="{y}" font-family="{MONO}" font-size="13" fill="{color}" font-weight="700">'
                 f'<tspan x="530">{num}</tspan><tspan x="578">{name}</tspan><tspan x="802">{meter}</tspan></text>')
        if note:
            b.append(text(866, y, note, 12.5))

    b.append(panel(516, 172, 512, 96, "Seed-Tabelle vbl_bahnhoefe: die Zeile zu diesem Bahnhof"))
    b.append(text(530, 223, "bahnhof", 13, mono=True, fill=GREY))
    b.append(text(608, 223, "Luzern Verkehrshaus", 13, mono=True, weight=700))
    b.append(f'<path d="M516 232 H1028" stroke="{LINE}"/>')
    b.append(text(530, 251, "bushalt", 13, mono=True, fill=GREY))
    b.append(text(608, 251, "Luzern, Verkehrshaus/Lido", 13, mono=True, weight=700, fill=GREEN))
    b.append(text(1014, 251, "Rang ②, 8 m weiter", 12.5, "end"))
    return page(472, "Wie die Abfrage die nächste Station eines Bahnhofs findet",
                "Um den Bahnhof Luzern Verkehrshaus liegt ein Kreis von 200 Metern. Darin liegen drei "
                "Stationen: Luzern, Brüelstrasse in 155 Metern, Luzern, Verkehrshaus/Lido in 163 Metern und "
                "Luzern, Brüel in 166 Metern. Eine Station ausserhalb des Kreises steht nicht im Ergebnis. "
                "Die Abfrage ordnet die drei nach Distanz. Am nächsten ist Brüelstrasse, in der Seed-Tabelle "
                "steht Verkehrshaus/Lido auf Rang 2.", "\n".join(b))


# Schritt 6: von den Rohzeilen zur Stufe ----------------------------------------------------------
def schritt_6():
    b = []

    def stage(x, y, w, name, count):
        return "\n".join([
            f'<rect x="{x}" y="{y}" width="{w}" height="44" rx="6" fill="{FILL}" stroke="{GREY}"/>',
            text(x + w / 2, y + 18, name, 13, "middle", 700, mono=True),
            text(x + w / 2, y + 35, count, 12, "middle"),
        ])

    def pill(x, y, label, color):
        w = 9 + 7.2 * len(label) + 9
        return (f'<rect x="{x}" y="{y - 14}" width="{w:.0f}" height="20" rx="10" fill="{color}"/>\n'
                + text(x + w / 2, y, label, 12, "middle", 700, fill="#ffffff"))

    cx = 280
    b.append(stage(30, 66, 500, "raw.alerts", "544 Zeilen"))
    b.append(stage(90, 160, 380, "stg_alerts", "321 Meldungen"))
    b.append(stage(135, 254, 290, "Vorauswahl", "19 Meldungen"))
    b.append(stage(135, 348, 290, "int_alerts_extracted", "19 Zeilen"))
    steps = ((116, GREY, None, "neueste Fassung pro Meldung", "dbt, Staging", MUTED),
             (210, INK, 1, "Störung mit Bahnhof aus der Seed-Tabelle", "Regel", INK),
             (304, PURPLE, 2, "jede Meldung genau einmal", "Sprachmodell", PURPLE),
             (398, INK, 3, "wo, was, wie lange", "Regel in SQL", INK))
    for y, color, n, label, who, pillcolor in steps:
        b.append(arrow(cx, y, cx, y + 38, color))
        b.append(f'<path d="M{cx + 16} {y + 19} H526" stroke="{LINE}" stroke-width="1.5" stroke-dasharray="3 4"/>')
        if n:
            b.append(f'<circle cx="544" cy="{y + 19}" r="11" fill="{INK}"/>')
            b.append(text(544, y + 23.5, str(n), 12.5, "middle", 700, fill="#ffffff"))
        b.append(pill(566, y + 24, who, pillcolor))
        b.append(text(566 + 9 + 7.2 * len(who) + 9 + 12, y + 24, label, 12.5))

    for x, w, color, n, label in ((53, 170, ORANGE, "4", "Ersatzverkehr prüfen"),
                                  (235, 150, BLUE, "13", "Planungshinweis"), (397, 110, GREY, "2", "keine")):
        b.append(f'<rect x="{x}" y="442" width="{w}" height="62" rx="6" fill="#ffffff" stroke="{color}" '
                 f'stroke-width="2"/>')
        b.append(text(x + w / 2, 470, n, 22, "middle", 700, fill=color))
        b.append(text(x + w / 2, 491, label, 12.5, "middle", 700, fill=color))
    b.append(text(566, 470, "alert_decisions", 13, weight=700, mono=True))
    b.append(text(566, 488, "19 Zeilen, eine Stufe pro Meldung", 12))
    return frame(538, "Von den Rohzeilen zur Stufe: wer wo entscheidet, Oktober 2026",
                 "Oktober 2026: 544 Zeilen in raw.alerts werden zu 321 Meldungen in stg_alerts, je die "
                 "neueste Fassung. Eine Regel wählt 19 Störungen aus, die einen Bahnhof aus der Seed-Tabelle "
                 "nennen. Das Sprachmodell liest jede davon genau einmal und füllt 19 Zeilen in "
                 "int_alerts_extracted. Eine Regel in SQL vergibt die Stufen: 4 Ersatzverkehr prüfen, 13 "
                 "Planungshinweis, 2 keine.", "\n".join(b))


if __name__ == "__main__":
    for name, svg in (("lektion-3-fall-lage.svg", fall_lage()), ("lektion-3-fall-weg.svg", fall_weg()),
                      ("lektion-3-schritt-4.svg", schritt_4()), ("lektion-3-schritt-5.svg", schritt_5()),
                      ("lektion-3-schritt-6.svg", schritt_6())):
        open(name, "w", encoding="utf-8").write(svg)
    print("ok")
