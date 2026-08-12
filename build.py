"""Build the PDF of a plan from its JSON content file.

    python3 build.py maddy-09-en
    python3 build.py                -> builds every content/*.json

The layout comes from template/. The content comes from content/. You never
touch the template to change student or month.
"""
import json, pathlib, shutil, sys
from jinja2 import Environment, FileSystemLoader, select_autoescape
from playwright.sync_api import sync_playwright
from validate import check

HERE = pathlib.Path(__file__).parent
TPL = HERE / "template"
CONTENT = HERE / "content"
OUT = HERE / "out"


def load(name):
    """Load and validate. Incomplete content is refused: a clear message beats
    a blank area in the PDF that nobody notices."""
    path = CONTENT / f"{name}.json"
    if not path.exists():
        sys.exit(f"File not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        sys.exit(f"{name}.json : invalid JSON at line {e.lineno}, "
                 f"column {e.colno} ({e.msg})")
    errs, warns = check(data)
    for w in warns:
        print(f"  note   {w}")
    if errs:
        for e in errs:
            print(f"  ERROR  {e}")
        sys.exit(f"{name}.json : {len(errs)} error(s), nothing was built. "
                 f"Run 'python3 validate.py {name}' for the detail.")
    return data


def render_html(name):
    data = load(name)
    env = Environment(loader=FileSystemLoader(TPL),
                      autoescape=select_autoescape(["html"]),
                      trim_blocks=True, lstrip_blocks=True)
    html = env.get_template("base.html").render(**data)
    OUT.mkdir(exist_ok=True)
    # the CSS is linked relatively, so it must sit next to the HTML
    shutil.copy(TPL / "style.css", OUT / "style.css")
    path = OUT / f"{name}.html"
    path.write_text(html, encoding="utf-8")
    return path


def to_pdf(html_path, pdf_path):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(html_path.as_uri(), wait_until="load")
        page.emulate_media(media="print")
        page.pdf(path=str(pdf_path), format="A4", print_background=True,
                 margin={"top": "0", "bottom": "0", "left": "0", "right": "0"},
                 prefer_css_page_size=True)
        browser.close()


def build(name):
    html = render_html(name)
    pdf = OUT / f"{name}.pdf"
    to_pdf(html, pdf)
    print(f"  {name}.json -> out/{pdf.name}")
    return pdf


if __name__ == "__main__":
    names = sys.argv[1:] or sorted(p.stem for p in CONTENT.glob("*.json"))
    if not names:
        sys.exit("No file in content/")
    for n in names:
        build(n)
