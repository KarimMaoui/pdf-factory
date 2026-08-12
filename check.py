"""Sanity-check a generated PDF.

Does not judge styling. Catches what actually breaks in practice: wrong paper
size, empty pages, text running past the gutter, text sitting too low, and page
numbers that disagree with the real position of the page.

Exits 1 when something is wrong, so it chains after build.py in a script.

    python3 check.py test-demo-en
"""
import fitz, pathlib, sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = pathlib.Path(__file__).parent
name = sys.argv[1] if len(sys.argv) > 1 else "maddy-09-en"
doc = fitz.open(HERE / "out" / f"{name}.pdf")

GUTTER = 51.0        # left and right margin of the source model
FLOOR = 800.0        # below this, content spills out of the usable area
problems = []

print(f"{name}.pdf : {doc.page_count} pages")
for i, page in enumerate(doc):
    w, h = page.rect.width, page.rect.height
    if abs(w - 595) > 3 or abs(h - 842) > 3:
        problems.append(f"page {i+1}: {w:.0f}x{h:.0f}pt instead of A4")

    lines = [l for b in page.get_text("dict")["blocks"] for l in b.get("lines", [])]
    txt = [l for l in lines if "".join(s["text"] for s in l["spans"]).strip()]
    if not txt:
        problems.append(f"page {i+1}: empty page")
        continue

    for l in txt:
        x0, y0, x1, y1 = l["bbox"]
        content = "".join(s["text"] for s in l["spans"]).strip()
        if max(s["size"] for s in l["spans"]) > 100:
            continue   # cover watermark, bleeding off the page is intended
        if x1 > w - GUTTER + 2:
            problems.append(f"page {i+1}: overflows right (x={x1:.0f}) "
                            f"{content[:40]!r}")
        if x0 < GUTTER - 22:
            problems.append(f"page {i+1}: overflows left (x={x0:.0f}) "
                            f"{content[:40]!r}")
        if y1 > FLOOR:
            problems.append(f"page {i+1}: sits too low (y={y1:.0f}) "
                            f"{content[:40]!r}")

    # the cover carries no number, every other page carries its own rank
    printed = ""
    for l in txt:
        x0, y0, x1, y1 = l["bbox"]
        if x1 > 520 and y0 < 50:
            printed = "".join(s["text"] for s in l["spans"]).strip()
    expected = "" if i == 0 else str(i + 1)
    if printed != expected:
        problems.append(f"page {i+1}: printed number {printed or 'none'!r} "
                        f"instead of {expected or 'none'!r}")

    ys = [l["bbox"][3] for l in txt]
    print(f"  page {i+1}: {len(txt):3} lines, last at y={max(ys):.0f}pt, "
          f"number {printed or '-'}")

print()
if problems:
    print(f"{len(problems)} problem(s):")
    for p in problems[:25]:
        print("  -", p)
    sys.exit(1)
print("No overflow detected.")
