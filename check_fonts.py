"""Verifie quelles polices Chromium trouve reellement sur cette machine.

A lancer avant le premier build sur un nouvel ordinateur. Deux machines qui
resolvent les memes polices produisent des PDF identiques. Sinon la mise en
page reste correcte mais les retours a la ligne bougent.

Methode: on mesure la largeur d'une chaine test avec la police demandee et un
repli connu, puis sans elle. Si la largeur ne change pas, la police est absente.
document.fonts.check ne sert a rien ici, il renvoie vrai meme pour une police
inexistante.

    python check_fonts.py
"""
import sys
from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")

STACKS = {
    "texte courant": ["Carlito", "Calibri", "Helvetica Neue", "Arial"],
    "titres":        ["Verdana", "DejaVu Sans", "Helvetica Neue", "Arial"],
    "chinois":       ["Noto Sans SC", "PingFang SC", "Microsoft YaHei", "SimSun"],
}
REFERENCE = {"texte courant": "Calibri", "titres": "Verdana",
             "chinois": "Microsoft YaHei"}

PROBE = """(name) => {
  const sample = /[\\u4e00-\\u9fff]/.test(name) ? name : 'mmmmmwwwwwlliIWWM1234';
  const span = document.createElement('span');
  span.textContent = 'mmmmmwwwwwlliIWWM1234 \\u4e2d\\u6587\\u6d4b\\u8bd5';
  span.style.cssText = 'position:absolute;left:-9999px;font-size:120px;white-space:nowrap';
  document.body.appendChild(span);
  const widths = [];
  for (const base of ['monospace', 'serif']) {
    span.style.fontFamily = base;
    const before = span.offsetWidth;
    span.style.fontFamily = `"${name}", ${base}`;
    widths.push(span.offsetWidth !== before);
  }
  span.remove();
  return widths.some(Boolean);
}"""

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.set_content("<body></body>")
    seen = {}
    for names in STACKS.values():
        for n in names:
            seen.setdefault(n, page.evaluate(PROBE, n))
    browser.close()

print("Polices vues par Chromium sur cette machine\n")
warnings = []
for label, names in STACKS.items():
    used = next((n for n in names if seen[n]), None)
    ref = REFERENCE[label]
    print(f"  {label}  (reference du gabarit: {ref})")
    for n in names:
        star = "   <- utilisee ici" if n == used else ""
        print(f"     {'trouvee' if seen[n] else 'absente':8} {n}{star}")
    if used is None:
        warnings.append(f"{label}: aucune police de la pile presente")
    elif used != ref and not (used in ("Carlito", "Calibri")
                              and ref in ("Carlito", "Calibri")):
        warnings.append(f"{label}: {used} au lieu de {ref}, "
                        f"les retours a la ligne differeront")
    print()

if warnings:
    print("A savoir:")
    for w in warnings:
        print("  -", w)
    sys.exit(1)
print("Piles identiques a la machine de reference. Sorties comparables.")
