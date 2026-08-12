"""Validate a content file before building the PDF.

Two jobs.

1. Repair what breaks mechanically when JSON is pasted out of a chat: code
   fences, curly quotes, trailing commas, a byte order mark. These are not the
   AI's fault and not worth a round trip, so they are fixed in place.

2. Refuse anything structurally wrong, and say exactly which field, so the
   message can be pasted straight back to the AI. This is what keeps the
   format stable over months: the template never bends to the content, the
   content has to match the template.

    python3 validate.py maddy-09-en
    python3 validate.py                 -> every content/*.json
"""
import json, pathlib, re, sys

sys.stdout.reconfigure(encoding="utf-8")
CONTENT = pathlib.Path(__file__).parent / "content"

# Exact field names allowed at each level. Anything else is drift: the AI
# renamed a field, invented one, or dropped a level. Caught as an error rather
# than silently ignored, because a renamed field renders as a blank area.
ALLOWED = {
    "root":  {"lang", "student", "plan_label", "cover", "intro", "weeks", "vocab"},
    "cover": {"watermark", "name", "title", "subtitle", "stats", "footer", "ring"},
    "stat":  {"value", "label_lines"},
    "ring":  {"value", "label"},
    "intro": {"title", "cards", "recap_title", "recap"},
    "card":  {"label", "title", "text", "minutes", "unit"},
    "recap": {"label", "paras", "text"},
    "week":  {"label", "title", "dates", "days"},
    "day":   {"num", "dow", "tasks"},
    "task":  {"track", "text", "dur"},
    "vocab": {"title", "header", "note", "sets"},
    "set":   {"label", "rows"},
    "row":   {"word", "pos", "gloss"},
}


def repair(raw):
    """Fix the mechanical damage of a copy-paste. Returns (text, list of fixes)."""
    fixes = []
    if raw.startswith("\ufeff"):
        raw = raw.lstrip("\ufeff")
        fixes.append("removed a byte order mark")

    stripped = raw.strip()
    if stripped.startswith("```"):
        stripped = re.sub(r"^```[a-zA-Z]*\s*", "", stripped)
        stripped = re.sub(r"\s*```$", "", stripped)
        raw = stripped
        fixes.append("removed the surrounding code fence")

    # Curly double quotes break JSON syntax. Apostrophes inside sentences are
    # left alone, only the double-quote pair is normalised.
    if "\u201c" in raw or "\u201d" in raw:
        raw = raw.replace("\u201c", '"').replace("\u201d", '"')
        fixes.append("replaced curly double quotes with straight ones")

    n = len(re.findall(r",\s*,", raw))
    if n:
        raw = re.sub(r",(\s*,)+", ",", raw)
        fixes.append(f"removed {n} duplicated comma(s)")

    n = len(re.findall(r",(\s*[}\]])", raw))
    if n:
        raw = re.sub(r",(\s*[}\]])", r"\1", raw)
        fixes.append(f"removed {n} trailing comma(s)")

    return raw, fixes


def read_content(path):
    """Read, repair in place if needed, parse. Raises ValueError with a plain
    message when the JSON still cannot be parsed."""
    raw = path.read_text(encoding="utf-8")
    fixed, fixes = repair(raw)
    if fixes:
        path.write_text(fixed, encoding="utf-8")
        for f in fixes:
            print(f"  fixed  {f}")
    try:
        return json.loads(fixed)
    except json.JSONDecodeError as e:
        line = fixed.splitlines()[e.lineno - 1] if e.lineno <= len(
            fixed.splitlines()) else ""
        raise ValueError(
            f"invalid JSON at line {e.lineno}, column {e.colno}: {e.msg}\n"
            f"         the line reads: {line.strip()[:70]}") from None


def check(data):
    errs, warns = [], []

    def keys(obj, level, where):
        if not isinstance(obj, dict):
            return
        for k in set(obj) - ALLOWED[level]:
            errs.append(f"{where}.{k} : unexpected field. Allowed here: "
                        f"{', '.join(sorted(ALLOWED[level]))}")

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

    keys(data, "root", "root")
    lang = need(data, "lang", "root")
    if lang not in (None, "en", "zh"):
        errs.append(f"root.lang : {lang!r} instead of 'en' or 'zh'")
    need(data, "student", "root")
    need(data, "plan_label", "root")

    cov = need(data, "cover", "root", dict)
    if cov is not None:
        keys(cov, "cover", "cover")
        for k in ("watermark", "name", "title", "footer"):
            need(cov, k, "cover")
        need(cov, "subtitle", "cover", list)
        stats = need(cov, "stats", "cover", list)
        for i, s in enumerate(stats or []):
            keys(s, "stat", f"cover.stats[{i}]")
            need(s, "value", f"cover.stats[{i}]")
            lines = need(s, "label_lines", f"cover.stats[{i}]", list)
            if lines is not None and len(lines) > 2:
                warns.append(f"cover.stats[{i}].label_lines : {len(lines)} "
                             f"lines, the model uses 2 at most")
        if stats is not None and not 1 <= len(stats) <= 3:
            errs.append(f"cover.stats : {len(stats)} entries, 1 to 3 allowed")
        ring = need(cov, "ring", "cover", dict)
        if ring is not None:
            keys(ring, "ring", "cover.ring")
            need(ring, "value", "cover.ring")
            need(ring, "label", "cover.ring", allow_empty=True)

    intro = need(data, "intro", "root", dict)
    if intro is not None:
        keys(intro, "intro", "intro")
        need(intro, "title", "intro")
        need(intro, "recap_title", "intro")
        cards = need(intro, "cards", "intro", list)
        # one card per real track. The grid follows the count, so there is no
        # reason to invent a track just to fill a third column.
        if cards is not None and not 1 <= len(cards) <= 3:
            errs.append(f"intro.cards : {len(cards)} cards, 1 to 3 allowed. "
                        f"Use one card per track the student actually has")
        for i, c in enumerate(cards or []):
            keys(c, "card", f"intro.cards[{i}]")
            for k in ("label", "title", "text", "minutes", "unit"):
                need(c, k, f"intro.cards[{i}]")
        recap = need(intro, "recap", "intro", list)
        if recap is not None and not 1 <= len(recap) <= 3:
            errs.append(f"intro.recap : {len(recap)} columns, 1 to 3 allowed")
        for i, c in enumerate(recap or []):
            keys(c, "recap", f"intro.recap[{i}]")
            need(c, "label", f"intro.recap[{i}]")
            need(c, "paras", f"intro.recap[{i}]", list)

    durs, tracks = [], []
    weeks = need(data, "weeks", "root", list)
    if weeks is not None and not weeks:
        errs.append("root.weeks : no week, the plan would have no content")
    for i, w in enumerate(weeks or []):
        at = f"weeks[{i}]"
        keys(w, "week", at)
        for k in ("label", "title", "dates"):
            need(w, k, at)
        days = need(w, "days", at, list)
        for j, d in enumerate(days or []):
            dat = f"{at}.days[{j}]"
            keys(d, "day", dat)
            need(d, "num", dat)
            need(d, "dow", dat)
            tasks = need(d, "tasks", dat, list)
            if tasks is not None and len(tasks) > 5:
                warns.append(f"{dat}.tasks : {len(tasks)} tracks, past 5 the "
                             f"day may push the card too far down")
            for k, t in enumerate(tasks or []):
                keys(t, "task", f"{dat}.tasks[{k}]")
                for f in ("track", "text", "dur"):
                    need(t, f, f"{dat}.tasks[{k}]")
                if isinstance(t, dict):
                    if isinstance(t.get("dur"), str):
                        durs.append(t["dur"])
                    if isinstance(t.get("track"), str):
                        tracks.append(t["track"])
                    if len(str(t.get("text", ""))) > 260:
                        warns.append(f"{dat}.tasks[{k}].text : "
                                     f"{len(t['text'])} characters, long "
                                     f"enough to stretch the day row")
                    # a padded task: a track that does not apply that day was
                    # kept with nothing in it, or a zero duration. Drop the
                    # task instead, the layout handles a day with fewer tracks.
                    if not str(t.get("text", "")).strip():
                        errs.append(f"{dat}.tasks[{k}] : no text. If that track "
                                    f"does not apply that day, remove the task "
                                    f"rather than leaving it empty")
                    if re.match(r"^0\D", str(t.get("dur", "")).strip()):
                        errs.append(f"{dat}.tasks[{k}].dur : {t['dur']!r}. A "
                                    f"zero duration means the track does not "
                                    f"apply, so remove the task")

    vocab = need(data, "vocab", "root", list)
    for i, v in enumerate(vocab or []):
        at = f"vocab[{i}]"
        keys(v, "vocab", at)
        need(v, "title", at)
        need(v, "header", at)
        need(v, "note", at, allow_empty=True)
        sets = need(v, "sets", at, list)

        # Does the page physically fit? Cotes taken from style.css.
        if isinstance(sets, list) and sets:
            note = str(v.get("note", "") or "")
            note_h = 0.0
            top = 176.0                      # .vocab .body.no-note
            if note:
                top = 181.0                  # .vocab .body
                lines = max(1, -(-len(note) // 105))   # ~105 chars per line
                note_h = lines * 15.82 + 16.5          # line-height + margin
            rows = sum(len(s.get("rows", []) or []) for s in sets)
            h = top + note_h + len(sets) * 18.4 + rows * 20.25 \
                + (len(sets) - 1) * 10.9
            if h > 800:
                over = h - 800
                per_set = rows / len(sets)
                fits = int((800 - top - note_h - len(sets) * 18.4
                            - (len(sets) - 1) * 10.9) // 20.25)
                errs.append(
                    f"{at} : {len(sets)} sets of about {per_set:.0f} rows "
                    f"reaches {h:.0f}pt, which is {over:.0f}pt past the bottom "
                    f"of the page. Keep at most {fits} rows on this page, for "
                    f"instance {len(sets)} sets of {fits // len(sets)}, or move "
                    f"a set to another vocabulary page")

        for j, s in enumerate(sets or []):
            sat = f"{at}.sets[{j}]"
            keys(s, "set", sat)
            need(s, "label", sat)
            rows = need(s, "rows", sat, list)
            for k, r in enumerate(rows or []):
                keys(r, "row", f"{sat}.rows[{k}]")
                for f in ("word", "pos", "gloss"):
                    need(r, f, f"{sat}.rows[{k}]")
                if isinstance(r, dict) and len(str(r.get("gloss", ""))) > 95:
                    warns.append(f"{sat}.rows[{k}].gloss : {len(r['gloss'])} "
                                 f"characters, designed to fit on one line")

    # drift checks: the AI tends to reword labels and units it was told to keep
    units = {re.sub(r"^[\d\s]+", "", d).strip() for d in durs if d}
    if len(units) > 1:
        warns.append(f"tasks.dur : mixed units {sorted(units)}. The model uses "
                     f"one form throughout, for instance '10 min'")
    seen = {}
    for t in tracks:
        seen.setdefault(t.casefold(), set()).add(t)
    for variants in seen.values():
        if len(variants) > 1:
            errs.append(f"tasks.track : the same track is spelled several ways "
                        f"{sorted(variants)}. Pick one and use it everywhere")
    if len(seen) > 6:
        warns.append(f"tasks.track : {len(seen)} different tracks "
                     f"{sorted(next(iter(v)) for v in seen.values())}. The "
                     f"model uses 3")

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
            data = read_content(path)
        except ValueError as e:
            print(f"  ERROR  {e}")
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
