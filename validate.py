"""Valide un fichier de contenu avant de construire le PDF.

Signale tous les problemes d'un coup, avec le chemin exact du champ fautif,
plutot que de laisser le gabarit produire une page vide en silence.

    python validate.py maddy-09-en
"""
import json, pathlib, sys

sys.stdout.reconfigure(encoding="utf-8")
CONTENT = pathlib.Path(__file__).parent / "content"


def check(data):
    errs, warns = [], []

    def need(obj, key, where, kind=str, allow_empty=False):
        if not isinstance(obj, dict) or key not in obj:
            errs.append(f"{where}.{key} : champ absent")
            return None
        v = obj[key]
        if not isinstance(v, kind):
            errs.append(f"{where}.{key} : {type(v).__name__} au lieu de "
                        f"{kind.__name__}")
            return None
        if not allow_empty and isinstance(v, (str, list)) and not v:
            warns.append(f"{where}.{key} : vide")
        return v

    lang = need(data, "lang", "racine")
    if lang not in (None, "en", "zh"):
        errs.append(f"racine.lang : {lang!r} au lieu de 'en' ou 'zh'")
    need(data, "student", "racine")
    need(data, "plan_label", "racine")

    cov = need(data, "cover", "racine", dict)
    if cov is not None:
        for k in ("watermark", "name", "title", "footer"):
            need(cov, k, "cover")
        need(cov, "subtitle", "cover", list)
        stats = need(cov, "stats", "cover", list)
        for i, s in enumerate(stats or []):
            need(s, "value", f"cover.stats[{i}]")
            lines = need(s, "label_lines", f"cover.stats[{i}]", list)
            if lines is not None and len(lines) > 2:
                warns.append(f"cover.stats[{i}].label_lines : {len(lines)} "
                             f"lignes, le modele en met 2 au maximum")
        ring = need(cov, "ring", "cover", dict)
        if ring is not None:
            need(ring, "value", "cover.ring")
            need(ring, "label", "cover.ring", allow_empty=True)
        if stats is not None and len(stats) != 3:
            warns.append(f"cover.stats : {len(stats)} entrees, le modele en a 3")

    intro = need(data, "intro", "racine", dict)
    if intro is not None:
        need(intro, "title", "intro")
        need(intro, "recap_title", "intro")
        cards = need(intro, "cards", "intro", list)
        if cards is not None and len(cards) != 3:
            errs.append(f"intro.cards : {len(cards)} cartes, il en faut 3 "
                        f"(la grille a 3 colonnes)")
        for i, c in enumerate(cards or []):
            for k in ("label", "title", "text", "minutes", "unit"):
                need(c, k, f"intro.cards[{i}]")
        recap = need(intro, "recap", "intro", list)
        if recap is not None and len(recap) != 3:
            errs.append(f"intro.recap : {len(recap)} colonnes, il en faut 3")
        for i, c in enumerate(recap or []):
            need(c, "label", f"intro.recap[{i}]")
            need(c, "paras", f"intro.recap[{i}]", list)

    weeks = need(data, "weeks", "racine", list)
    for i, w in enumerate(weeks or []):
        at = f"weeks[{i}]"
        for k in ("label", "title", "dates"):
            need(w, k, at)
        days = need(w, "days", at, list)
        for j, d in enumerate(days or []):
            dat = f"{at}.days[{j}]"
            need(d, "num", dat)
            need(d, "dow", dat)
            tasks = need(d, "tasks", dat, list)
            if tasks is not None and len(tasks) > 5:
                warns.append(f"{dat}.tasks : {len(tasks)} pistes, au dela de 5 "
                             f"la journee risque de pousser la carte trop bas")
            for k, t in enumerate(tasks or []):
                for f in ("track", "text", "dur"):
                    need(t, f, f"{dat}.tasks[{k}]")

    vocab = need(data, "vocab", "racine", list)
    for i, v in enumerate(vocab or []):
        at = f"vocab[{i}]"
        need(v, "title", at)
        need(v, "header", at)
        need(v, "note", at, allow_empty=True)
        sets = need(v, "sets", at, list)
        for j, s in enumerate(sets or []):
            sat = f"{at}.sets[{j}]"
            need(s, "label", sat)
            rows = need(s, "rows", sat, list)
            for k, r in enumerate(rows or []):
                for f in ("word", "pos", "gloss"):
                    val = need(r, f, f"{sat}.rows[{k}]")
                if isinstance(r, dict) and len(str(r.get("gloss", ""))) > 95:
                    warns.append(f"{sat}.rows[{k}].gloss : {len(r['gloss'])} "
                                 f"caracteres, prevu pour tenir sur une ligne")

    return errs, warns


if __name__ == "__main__":
    names = sys.argv[1:] or sorted(p.stem for p in CONTENT.glob("*.json"))
    failed = False
    for name in names:
        path = CONTENT / f"{name}.json"
        print(f"--- {name}")
        if not path.exists():
            print(f"  fichier introuvable: {path}")
            failed = True
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            print(f"  JSON invalide ligne {e.lineno}, colonne {e.colno}: {e.msg}")
            failed = True
            continue
        errs, warns = check(data)
        for e in errs:
            print(f"  ERREUR  {e}")
        for w in warns:
            print(f"  avis    {w}")
        if not errs:
            n_days = sum(len(w.get("days", [])) for w in data.get("weeks", []))
            n_rows = sum(len(s.get("rows", [])) for v in data.get("vocab", [])
                         for s in v.get("sets", []))
            print(f"  valide : {len(data.get('weeks', []))} semaines, {n_days} jours, "
                  f"{len(data.get('vocab', []))} pages vocabulaire, {n_rows} entrees")
        else:
            failed = True
    sys.exit(1 if failed else 0)
