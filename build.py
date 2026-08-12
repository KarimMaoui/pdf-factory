"""Genere le PDF d'un plan a partir d'un fichier de contenu JSON.

    python build.py maddy-09-en
    python build.py                 -> construit tous les content/*.json

Le visuel vient de template/. Le contenu vient de content/. On ne touche
jamais au template pour changer d'eleve ou de mois.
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
    """Charge et valide. On refuse de construire un contenu incomplet: mieux
    vaut un message clair qu'une page vide dans le PDF."""
    path = CONTENT / f"{name}.json"
    if not path.exists():
        sys.exit(f"Fichier introuvable: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        sys.exit(f"{name}.json : JSON invalide ligne {e.lineno}, "
                 f"colonne {e.colno} ({e.msg})")
    errs, warns = check(data)
    for w in warns:
        print(f"  avis   {w}")
    if errs:
        for e in errs:
            print(f"  ERREUR {e}")
        sys.exit(f"{name}.json : {len(errs)} erreur(s), rien n'a ete construit. "
                 f"Lance 'python validate.py {name}' pour le detail.")
    return data


def render_html(name):
    data = load(name)
    env = Environment(loader=FileSystemLoader(TPL),
                      autoescape=select_autoescape(["html"]),
                      trim_blocks=True, lstrip_blocks=True)
    html = env.get_template("base.html").render(**data)
    OUT.mkdir(exist_ok=True)
    # le CSS est charge en relatif, il doit etre a cote du HTML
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
        sys.exit("Aucun fichier dans content/")
    for n in names:
        build(n)
