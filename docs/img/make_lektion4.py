"""Erzeugt das SVG für Lektion 4, Schritt 3, im Stil der Grafiken aus Lektion 3.

Regel für Grafiken (.github/STIL.md): Beschriftungen, keine Sätze. Was erklärt werden muss,
steht im Text oder in einer Tabelle neben der Grafik."""

SANS = "-apple-system, 'Segoe UI', Helvetica, Arial, 'DejaVu Sans', sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'DejaVu Sans Mono', monospace"
INK, GREY, LINE, FILL, BLUE, BLUEFILL = "#1f2328", "#8c959f", "#d0d7de", "#f6f8fa", "#0969da", "#ddf4ff"
W = 1044


def text(x, y, s, size=12, anchor="start", weight=400, mono=False, fill=INK):
    fam = MONO if mono else SANS
    return (f'<text x="{x}" y="{y}" font-family="{fam}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}" font-weight="{weight}">{s}</text>')


def box(x, y, w, h, title, lines, fill=FILL, stroke=GREY, mono_title=True, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{fill}" stroke="{stroke}"{d}/>']
    cx = x + w / 2
    ty = y + 19
    out.append(text(cx, ty, title, 13, "middle", 700, mono=mono_title))
    for i, l in enumerate(lines):
        out.append(text(cx, ty + 17 * (i + 1), l, 12, "middle"))
    return "\n".join(out)


def arrow(x1, y1, x2, y2, label=None, lx=None, ly=None, color=GREY):
    out = [f'<path d="M{x1} {y1} L{x2} {y2}" stroke="{color}" stroke-width="2.5"/>']
    import math
    ang = math.atan2(y2 - y1, x2 - x1)
    s = 11
    p1 = (x2 - s * math.cos(ang - 0.4), y2 - s * math.sin(ang - 0.4))
    p2 = (x2 - s * math.cos(ang + 0.4), y2 - s * math.sin(ang + 0.4))
    out.append(f'<path d="M{x2} {y2} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" fill="{color}"/>')
    if label:
        out.append(text(lx, ly, label, 12, "middle", 400))
    return "\n".join(out)


def frame(h, title, desc, body):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" role="img" aria-labelledby="t d">
<title id="t">{title}</title>
<desc id="d">{desc}</desc>
<rect width="{W}" height="{h}" fill="#ffffff"/>
<rect x="16" y="16" width="{W - 32}" height="{h - 32}" rx="6" fill="#ffffff" stroke="{LINE}"/>
<path d="M16 46 V22 a6 6 0 0 1 6 -6 H{W - 22} a6 6 0 0 1 6 6 V46 Z" fill="{FILL}" stroke="{LINE}"/>
{text(30, 36, title, 13.5, "start", 700)}
{body}
</svg>
'''


# Der Aufbau des Agenten: Eingaben, Loop, Diagnose, und der eine Schreibzugriff ----------------
def part(x, y, w, h, title, ident, desc, fill=FILL, stroke=GREY, code=True):
    """Kasten mit drei Zeilen: Begriff, Bezeichner im Code (code=True) oder Zusatz, Stichwort."""
    cx = x + w / 2
    return "\n".join([
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{fill}" stroke="{stroke}"/>',
        text(cx, y + 19, title, 13, "middle", 700),
        text(cx, y + 36, ident, 11.5, "middle", 400, mono=code, fill=GREY),
        text(cx, y + 53, desc, 12, "middle"),
    ])


def agent():
    b = []
    # Rahmen: alles darin hat nur Lesezugriff
    b.append(f'<rect x="30" y="66" width="700" height="334" rx="8" fill="#ffffff" stroke="{BLUE}" stroke-dasharray="6 5"/>')
    b.append(text(44, 87, "nur Lesezugriff", 12.5, "start", 700, fill=BLUE))
    # Vier Eingaben links
    ys = (100, 170, 240, 310)
    b.append(part(44, ys[0], 226, 62, "Execution-ID", "Argument des Jobs", "die Eingabe, pro Lauf anders",
                  code=False))
    b.append(part(44, ys[1], 226, 62, "Instruction", "INSTRUCTION in main.py", "Vorgehen in fünf Schritten"))
    b.append(part(44, ys[2], 226, 62, "Tools", "tools.py und ADK", "10 eigene, dazu das BigQuery-Tool"))
    b.append(part(44, ys[3], 226, 62, "Output-Schema", "Klasse Diagnose", "Kategorie, Fakten, Schlussfolgerungen"))
    # Modell in der Mitte
    b.append(part(350, 184, 170, 62, "Modell", "gemini-3.8-flash", "wählt den nächsten Tool Call",
                  fill=BLUEFILL, stroke=BLUE))
    for y, ty in zip(ys, (196, 208, 222, 234)):
        b.append(arrow(270, y + 31, 348, ty))
    # Tool rechts, ein Loop aus zwei Pfeilen
    b.append(part(580, 184, 130, 62, "Tool", "eine Python-Funktion", "liest und antwortet", code=False))
    b.append(arrow(520, 203, 578, 203, "Tool Call", 549, 194))
    b.append(arrow(578, 229, 520, 229, "Antwort", 549, 246))
    b.append(text(549, 170, "Loop: höchstens 30 Modellaufrufe, 10 Minuten", 11.5, "middle", 400, fill=GREY))
    # Ergebnis
    b.append(arrow(435, 248, 435, 308))
    b.append(part(330, 310, 210, 62, "Diagnose", "das ausgefüllte Schema", "Ursache, Vorschlag, Konfidenz",
                  code=False))
    b.append(text(716, 390, "BigQuery-Tool mit WriteMode.BLOCKED  ·  triage-sa ohne Rolle auf raw", 11.5, "end", 400, fill=GREY))
    # Ausserhalb des Rahmens: das Programm schreibt
    b.append(arrow(540, 341, 770, 341))
    b.append(part(772, 310, 240, 62, "Programm", "write_row()", "eine Zeile in ops.incidents", stroke=INK))
    b.append(text(892, 392, "einziger Schreibzugriff", 12.5, "middle", 700))
    b.append(text(892, 410, "abgesichert im Code und in IAM", 12, "middle"))
    # Legende
    b.append(f'<path d="M30 424 H1014" stroke="{LINE}" stroke-width="1.5"/>')
    b.append(text(30, 446, "Vier Teile eines Agenten:", 12.5, "start", 700))
    b.append(text(200, 446, "Modell  ·  Instruction  ·  Tools  ·  Loop", 12.5, "start"))
    b.append(text(1014, 446, "hier zusätzlich: ein Output-Schema", 12, "end", 400, fill=GREY))
    return frame(468, "Aufbau des Triage-Agenten",
                 "Execution-ID, Instruction, Tools und Output-Schema gehen ins Modell. Im Loop wählt das "
                 "Modell einen Tool Call, das Tool liest und antwortet, höchstens 30 Modellaufrufe und "
                 "10 Minuten lang. Am Ende steht die Diagnose als ausgefülltes Schema. Alles im "
                 "gestrichelten Rahmen hat nur Lesezugriff. Ausserhalb schreibt das Programm mit "
                 "write_row() eine Zeile in ops.incidents. Das ist der einzige Schreibzugriff, "
                 "abgesichert im Code und in IAM.",
                 "\n".join(b))


if __name__ == "__main__":
    open("lektion-4-schritt-3-agent.svg", "w", encoding="utf-8").write(agent())
    print("ok")
