"""Reports which fonts Chromium will actually use on this machine.

Run it before the first build on a new computer. Text width decides line
breaks, and line breaks decide block heights, so a different font means a
different layout even though nothing else changed.

Method: measure a test string with the requested font plus a known fallback,
then with the fallback alone. If the width does not move, the font is missing.
document.fonts.check is useless here, it returns true even for fonts that do
not exist.

    python3 check_fonts.py
"""
import sys
from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")

# Order matches style.css: the first font found is the one Chromium uses.
# "ok" lists the fonts the template was calibrated for. Carlito and Calibri
# share metrics, so either produces identical line breaks.
STACKS = {
    "body text": {
        "stack": ["Carlito", "Calibri", "Helvetica Neue", "Arial"],
        "ok": {"Carlito", "Calibri"},
        # Carlito and Calibri are metric clones: either one breaks lines the
        # same way, so there is nothing to report when one stands in for the
        # other.
        "interchangeable": True,
        "fix": "install Carlito: https://fonts.google.com/specimen/Carlito",
    },
    "headings": {
        "stack": ["Verdana", "DejaVu Sans", "Helvetica Neue", "Arial"],
        "ok": {"Verdana", "DejaVu Sans"},
        "fix": "Verdana ships with macOS and Windows, check your font setup",
    },
    "chinese": {
        "stack": ["Noto Sans SC", "PingFang SC", "Microsoft YaHei", "SimSun"],
        "ok": {"Noto Sans SC", "PingFang SC", "Microsoft YaHei"},
        "fix": "install Noto Sans SC: "
               "https://fonts.google.com/noto/specimen/Noto+Sans+SC",
    },
}

PROBE = """(name) => {
  const span = document.createElement('span');
  span.textContent = 'mmmmmwwwwwlliIWWM1234 \\u4e2d\\u6587\\u6d4b\\u8bd5';
  span.style.cssText =
    'position:absolute;left:-9999px;font-size:120px;white-space:nowrap';
  document.body.appendChild(span);
  const moved = ['monospace', 'serif'].map(base => {
    span.style.fontFamily = base;
    const before = span.offsetWidth;
    span.style.fontFamily = `"${name}", ${base}`;
    return span.offsetWidth !== before;
  });
  span.remove();
  return moved.some(Boolean);
}"""

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.set_content("<body></body>")
    seen = {}
    for cfg in STACKS.values():
        for name in cfg["stack"]:
            seen.setdefault(name, page.evaluate(PROBE, name))
    browser.close()

print("Fonts Chromium can see on this machine\n")
problems, notes = [], []

for label, cfg in STACKS.items():
    used = next((n for n in cfg["stack"] if seen[n]), None)
    print(f"  {label}")
    for name in cfg["stack"]:
        state = "found  " if seen[name] else "missing"
        arrow = "   <- will be used" if name == used else ""
        print(f"     {state} {name}{arrow}")
    print()

    if used is None:
        problems.append(f"{label}: no font from the stack is installed. "
                        f"{cfg['fix']}")
    elif used not in cfg["ok"]:
        problems.append(f"{label}: falling back to {used}, which the template "
                        f"was not calibrated for. Line breaks will differ. "
                        f"{cfg['fix']}")
    elif used != cfg["stack"][0] and not cfg.get("interchangeable"):
        notes.append(f"{label}: using {used}. Fine, but another machine using "
                     f"{cfg['stack'][0]} may break lines differently.")

for n in notes:
    print("note:", n)
if problems:
    print()
    for p_ in problems:
        print("PROBLEM:", p_)
    sys.exit(1)
if not notes:
    print("All stacks resolve to a calibrated font.")
