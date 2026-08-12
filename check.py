"""Controle de sante d'un PDF genere. Ne verifie pas le style, mais tout ce
qui casse en pratique: debordement de page, texte tronque, zones vides.

    python check.py test-demo-en
"""
import fitz, pathlib, sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = pathlib.Path(__file__).parent
name = sys.argv[1] if len(sys.argv) > 1 else "maddy-09-en"
doc = fitz.open(HERE / "out" / f"{name}.pdf")

MARGIN = 51.0          # gouttiere du modele
FOOT = 800.0           # au dela, on deborde du bas utile
problems = []

print(f"{name}.pdf : {doc.page_count} pages")
for i, page in enumerate(doc):
    w, h = page.rect.width, page.rect.height
    if abs(w - 595) > 3 or abs(h - 842) > 3:
        problems.append(f"p{i+1}: format {w:.0f}x{h:.0f}pt au lieu de A4")

    lines = [l for b in page.get_text("dict")["blocks"] for l in b.get("lines", [])]
    txt = [l for l in lines if "".join(s["text"] for s in l["spans"]).strip()]
    if not txt:
        problems.append(f"p{i+1}: page vide")
        continue

    for l in txt:
        x0, y0, x1, y1 = l["bbox"]
        content = "".join(s["text"] for s in l["spans"]).strip()
        size = max(s["size"] for s in l["spans"])
        if size > 100:
            continue   # filigrane de couverture: le debord est voulu
        if x1 > w - MARGIN + 2:
            problems.append(f"p{i+1}: depasse a droite (x={x1:.0f}) {content[:40]!r}")
        if x0 < MARGIN - 22:
            problems.append(f"p{i+1}: depasse a gauche (x={x0:.0f}) {content[:40]!r}")
        if y1 > FOOT:
            problems.append(f"p{i+1}: trop bas (y={y1:.0f}) {content[:40]!r}")

    # numero de page: absent sur la couverture, sinon egal au rang de la page
    printed = ""
    for l in txt:
        x0, y0, x1, y1 = l["bbox"]
        if x1 > 520 and y0 < 50:
            printed = "".join(s["text"] for s in l["spans"]).strip()
    expected = "" if i == 0 else str(i + 1)
    if printed != expected:
        problems.append(f"p{i+1}: numero imprime {printed or 'aucun'!r} "
                        f"au lieu de {expected or 'aucun'!r}")

    ys = [l["bbox"][3] for l in txt]
    print(f"  p{i+1}: {len(txt):3} lignes, derniere a y={max(ys):.0f}pt, "
          f"numero {printed or '-'}")

print()
if problems:
    print(f"{len(problems)} probleme(s):")
    for p in problems[:25]:
        print("  -", p)
    sys.exit(1)
print("Aucun debordement detecte.")
