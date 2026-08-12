"""Validate a content file before building the PDF.

Reports every problem at once, with the exact path of the offending field,
instead of letting the template quietly render a blank area.

    python3 validate.py maddy-09-en
    python3 validate.py                 -> every content/*.json
"""
import json, pathlib, sys

sys.stdout.reconfigure(encoding="utf-8")
CONTENT = pathlib.Path(__file__).parent / "content"


def check(data):
    errs, warns = [], []

    def need(obj, key, where, kind=str, allow_empty=False):
        if not isinstance(obj, dict) or key not in obj:
            errs.append(f"{where}.{key} : field missing")
            return None
        v = obj[key]
        if not isinstance(v, kind):
            errs.append(f"{where}.{key} : {type(v).__name__} instead of "
                        f"{kind.__name__}")
            return None
        if not allow_empty and isinstance(v, (str, list)) and not v:
            warns.append(f"{where}.{key} : empty")
        return v

    lang = need(data, "lang", "root")
    if lang not in (None, "en", "zh"):
        errs.append(f"root.lang : {lang!r} instead of 'en' or 'zh'")
    need(data, "student", "root")
    need(data, "plan_label", "root")

    cov = need(data, "cover", "root", dict)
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
                             f"lines, the model uses 2 at most")
        ring = need(cov, "ring", "cover", dict)
        if ring is not None:
            need(ring, "value", "cover.ring")
            need(ring, "label", "cover.ring", allow_empty=True)
        if stats is not None and len(stats) != 3:
            warns.append(f"cover.stats : {len(stats)} entries, the model has 3")

    intro = need(data, "intro", "root", dict)
    if intro is not None:
        need(intro, "title", "intro")
        need(intro, "recap_title", "intro")
        cards = need(intro, "cards", "intro", list)
        if cards is not None and len(cards) != 3:
            errs.append(f"intro.cards : {len(cards)} cards, 3 are required "
                        f"(the grid has 3 columns)")
        for i, c in enumerate(cards or []):
            for k in ("label", "title", "text", "minutes", "unit"):
                need(c, k, f"intro.cards[{i}]")
        recap = need(intro, "recap", "intro", list)
        if recap is not None and len(recap) != 3:
            errs.append(f"intro.recap : {len(recap)} columns, 3 are required")
        for i, c in enumerate(recap or []):
            need(c, "label", f"intro.recap[{i}]")
            need(c, "paras", f"intro.recap[{i}]", list)

    weeks = need(data, "weeks", "root", list)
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
                warns.append(f"{dat}.tasks : {len(tasks)} tracks, past 5 the "
                             f"day may push the card too far down")
            for k, t in enumerate(tasks or []):
                for f in ("track", "text", "dur"):
                    need(t, f, f"{dat}.tasks[{k}]")

    vocab = need(data, "vocab", "root", list)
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
                    need(r, f, f"{sat}.rows[{k}]")
                if isinstance(r, dict) and len(str(r.get("gloss", ""))) > 95:
                    warns.append(f"{sat}.rows[{k}].gloss : {len(r['gloss'])} "
                                 f"characters, designed to fit on one line")

    return errs, warns


if __name__ == "__main__":
    names = sys.argv[1:] or sorted(p.stem for p in CONTENT.glob("*.json"))
    failed = False
    for name in names:
        path = CONTENT / f"{name}.json"
        print(f"--- {name}")
        if not path.exists():
            print(f"  file not found: {path}")
            failed = True
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            print(f"  invalid JSON at line {e.lineno}, column {e.colno}: {e.msg}")
            failed = True
            continue
        errs, warns = check(data)
        for e in errs:
            print(f"  ERROR  {e}")
        for w in warns:
            print(f"  note   {w}")
        if not errs:
            n_days = sum(len(w.get("days", [])) for w in data.get("weeks", []))
            n_rows = sum(len(s.get("rows", [])) for v in data.get("vocab", [])
                         for s in v.get("sets", []))
            print(f"  valid: {len(data.get('weeks', []))} weeks, {n_days} days, "
                  f"{len(data.get('vocab', []))} vocabulary pages, "
                  f"{n_rows} entries")
        else:
            failed = True
    sys.exit(1 if failed else 0)
