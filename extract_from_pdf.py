"""One-shot: extrait le contenu du PDF modele vers content/*.json.

A lancer une seule fois. Le docx converti a le chinois corrompu, le PDF non.

Deux specificites du PDF source, traitees ici:
  - le letter-spacing est encode en vrais espaces ('W E E K  O N E')
  - les pages chinoises utilisent une police Type3 par glyphe, donc chaque
    ideogramme est un span separe: on fusionne par ligne selon l'ecart en x

Usage:  python extract_from_pdf.py "../template a print.pdf"
"""
import fitz, json, re, sys, pathlib

sys.stdout.reconfigure(encoding="utf-8")

SRC = sys.argv[1] if len(sys.argv) > 1 else "../template a print.pdf"
OUT = pathlib.Path(__file__).parent / "content"
OUT.mkdir(exist_ok=True)

# (taille, couleur) -> role. Identique en EN et ZH.
ROLE = {
    (14.0, "#11492F"): "day_num",
    (7.4, "#77706B"): "small_grey",
    (6.8, "#1F7B4F"): "track",
    (8.5, "#333333"): "task",
    (7.2, "#9AA5A0"): "dur",
    (8.0, "#7FCFA5"): "pale_label",   # libelle de semaine ET libelle de carte
    (10.6, "#7FCFA5"): "ring_label",
    (12.5, "#FFFFFF"): "week_title",
    (8.0, "#BCD9C9"): "week_dates",
    (27.0, "#11492F"): "h1",
    (13.0, "#11492F"): "h2",
    (9.0, "#1A1A1A"): "hdr_name",
    (7.6, "#77706B"): "hdr_sub",
    (44.0, "#FFFFFF"): "cover_name",
    (150.0, "#FFFFFF"): "cover_mark",
    (14.0, "#0C3A29"): "cover_title",
    (11.5, "#FFFFFF"): "cover_sub",
    (26.0, "#0C3A29"): "stat_value",
    (8.0, "#11492F"): "cover_footer",
    (12.0, "#FFFFFF"): "card_title",
    (24.0, "#11492F"): "card_minutes",
    (7.6, "#17603E"): "card_unit",
    (8.6, "#DCECE4"): "card_body",
    (8.4, "#333333"): "col_body",
    (7.2, "#1F7B4F"): "col_label",
    # pages de reference vocabulaire
    (8.4, "#11492F"): "v_word",
    (7.2, "#77706B"): "v_pos",
    (7.4, "#1F7B4F"): "v_set",
    (9.2, "#333333"): "v_note",
    # la glose partage la signature de "task" (8.5 / #333333): meme role,
    # pages differentes, donc pas de conflit a l'usage.
}

CJK = r"\u3000-\u303f\u4e00-\u9fff\uff00-\uffef"


def hexc(c):
    return "#%02X%02X%02X" % tuple(round(x * 255) for x in fitz.sRGB_to_pdf(c)[:3])


def squeeze_cjk(s):
    """Retire les espaces entre deux caracteres CJK, garde ceux autour du latin."""
    return re.sub(rf"(?<=[{CJK}])[ ]+(?=[{CJK}])", "", s)


def despace(s):
    """Recolle un libelle dont le letter-spacing a ete encode en espaces.
    Espaces simples entre lettres, doubles entre mots. Le decoupage n'est pas
    parfait dans le PDF ('P R E PA R AT I O N'), donc on decide par groupe:
    majorite de tokens d'un seul caractere -> c'est un mot etale.
    A n'appliquer qu'aux libelles, jamais au texte courant."""
    s = s.replace("\u00a0", " ").strip()
    words = []
    for group in re.split(r" {2,}", s):
        toks = [t for t in group.split(" ") if t]
        if not toks:
            continue
        singles = sum(1 for t in toks if len(t) == 1)
        mean = sum(len(t) for t in toks) / len(toks)
        if len(toks) >= 2 and singles / len(toks) >= 0.5 and mean <= 1.5:
            words.append("".join(toks))
        else:
            words.append(" ".join(toks))
    return squeeze_cjk(" ".join(w for w in words if w)).strip()


def spans(page):
    """Spans fusionnes par ligne et par role, avec insertion d'espace selon
    l'ecart horizontal reel."""
    res = []
    for b in page.get_text("dict")["blocks"]:
        for line in b.get("lines", []):
            cur = None
            for s in line["spans"]:
                if not s["text"].strip():
                    continue
                role = ROLE.get((round(s["size"], 1), hexc(s["color"])))
                x0, x1 = s["bbox"][0], s["bbox"][2]
                if cur and cur["role"] == role and x0 - cur["x1"] < 0.5 * s["size"]:
                    sep = " " if x0 - cur["x1"] > 0.28 * s["size"] else ""
                    cur["t"] += sep + s["text"]
                    cur["x1"] = x1
                else:
                    cur = {"t": s["text"], "role": role, "x": round(x0, 1),
                           "x1": x1, "y": round(s["bbox"][1], 1)}
                    res.append(cur)
    res.sort(key=lambda s: (s["y"], s["x"]))
    return res


def flat(items, tracked=False):
    """Concatene des spans multi-lignes. tracked=True pour les libelles dont
    le letter-spacing doit etre recolle, False pour le texte courant."""
    join = " ".join((despace(i["t"]) if tracked else i["t"]) for i in items)
    return squeeze_cjk(re.sub(r"\s+", " ", join)).strip()


def pick(sp, role):
    return [s for s in sp if s["role"] == role]


def bands(anchors, pad):
    ys = [a["y"] for a in anchors]
    return [(y - pad, (ys[i + 1] - pad) if i + 1 < len(ys) else 1e9)
            for i, y in enumerate(ys)]


def parse_week(page):
    sp = spans(page)
    week = {
        "label": flat(pick(sp, "pale_label"), tracked=True),
        "title": flat(pick(sp, "week_title")),
        "dates": flat(pick(sp, "week_dates")),
        "days": [],
    }
    days = sorted(pick(sp, "day_num"), key=lambda s: s["y"])
    tracks = sorted(pick(sp, "track"), key=lambda s: s["y"])
    tasks, durs = pick(sp, "task"), pick(sp, "dur")
    dows = [s for s in pick(sp, "small_grey") if s["x"] < 200]

    entries = []
    for (lo, hi), lab in zip(bands(tracks, 4.0), tracks):
        entries.append({
            "y": lab["y"],
            "track": flat([lab], tracked=True),
            "text": flat([s for s in tasks
                          if lo <= s["y"] < hi and s["x"] > lab["x"] + 40]),
            "dur": flat([s for s in durs if lo <= s["y"] < hi][:1]),
        })

    for (lo, hi), d in zip(bands(days, 8.0), days):
        dow = [s for s in dows if lo <= s["y"] < hi]
        week["days"].append({
            "num": d["t"].strip(),
            "dow": flat(dow[:1], tracked=True),
            "tasks": [{k: e[k] for k in ("track", "text", "dur")}
                      for e in entries if lo <= e["y"] < hi],
        })
    return week


def parse_columns(page, label_role, body_role, para_gap=14.0):
    sp = spans(page)
    labels = sorted(pick(sp, label_role), key=lambda s: s["x"])
    cols = []
    for i, lab in enumerate(labels):
        x0 = lab["x"] - 14
        x1 = labels[i + 1]["x"] - 14 if i + 1 < len(labels) else 1e9
        body = sorted((s for s in pick(sp, body_role) if x0 <= s["x"] < x1),
                      key=lambda s: s["y"])
        # un ecart vertical superieur a l'interligne = nouveau paragraphe
        paras, cur, prev = [], [], None
        for s in body:
            if prev is not None and s["y"] - prev > para_gap:
                paras.append(flat(cur))
                cur = []
            cur.append(s)
            prev = s["y"]
        if cur:
            paras.append(flat(cur))
        cols.append({
            "label": flat([lab], tracked=True),
            "paras": paras,
            "text": " ".join(paras),
        })
    return cols


def parse_vocab(page):
    """Page de reference vocabulaire: un titre, une note optionnelle, puis des
    sets de 10 lignes (mot / nature / glose)."""
    sp = spans(page)
    words = sorted(pick(sp, "v_word"), key=lambda s: s["y"])
    poss, glosses = pick(sp, "v_pos"), pick(sp, "task")
    labels = sorted(pick(sp, "v_set"), key=lambda s: s["y"])

    sets = []
    for (lo, hi), lab in zip(bands(labels, 6.0), labels):
        rows = []
        for w in (x for x in words if lo <= x["y"] < hi):
            same = lambda items: [s for s in items if abs(s["y"] - w["y"]) < 6]
            rows.append({
                "word": w["t"].strip(),
                "pos": flat(same(poss)[:1]),
                "gloss": flat(same(glosses)),
            })
        sets.append({"label": flat([lab], tracked=True), "rows": rows})

    return {
        "title": flat(pick(sp, "h1")),
        "header": flat(pick(sp, "hdr_sub")),   # "Vocabulary reference"
        "note": flat(pick(sp, "v_note")),
        "sets": sets,
    }


def parse_cards(page):
    """Cartes de la page intro, ancrees sur le titre de carte. En chinois le
    libelle 'TRACK I' est tres espace, on le recolle par bande en x."""
    sp = spans(page)
    byx = lambda role: sorted(pick(sp, role), key=lambda s: s["x"])
    titles = byx("card_title")
    # la ligne "10 MINUTES ..." n'est pas alignee sur les cartes: on zippe par rang
    mins, units = byx("card_minutes"), byx("card_unit")
    cols = []
    for i, t in enumerate(titles):
        x0 = t["x"] - 20
        x1 = titles[i + 1]["x"] - 20 if i + 1 < len(titles) else 1e9
        inband = lambda role: [s for s in pick(sp, role) if x0 <= s["x"] < x1]
        cols.append({
            "label": flat(inband("pale_label"), tracked=True),
            "title": flat([t]),
            "text": flat(inband("card_body")),
            "minutes": flat(mins[i:i + 1]),
            "unit": flat(units[i:i + 1], tracked=True),
        })
    return cols


def parse_cover(page):
    sp = spans(page)
    small = pick(sp, "small_grey")
    stats = []
    for s in sorted(pick(sp, "stat_value"), key=lambda x: x["x"]):
        near = sorted((w for w in small if abs(w["x"] - s["x"]) < 14),
                      key=lambda w: w["y"])
        # on garde le decoupage en lignes du modele ("MINUTES" / "A DAY")
        stats.append({"value": s["t"].strip(),
                      "label_lines": [flat([w], tracked=True) for w in near]})
    return {
        "watermark": flat(pick(sp, "cover_mark"), tracked=True),
        "name": flat(pick(sp, "cover_name"), tracked=True),
        "title": flat(pick(sp, "cover_title"), tracked=True),
        "subtitle": [flat([s]) for s in pick(sp, "cover_sub")],
        "stats": stats,
        "footer": flat(pick(sp, "cover_footer"), tracked=True),
        "ring": {"value": stats[0]["value"] if stats else "30",
                 "label": flat(pick(sp, "ring_label"), tracked=True)},
    }


def build(doc, offset, lang):
    intro = doc[offset + 1]
    sp1 = spans(intro)
    cards = parse_cards(intro)
    return {
        "lang": lang,
        "student": flat(pick(sp1, "hdr_name")),
        "plan_label": flat(pick(sp1, "hdr_sub")),
        "cover": parse_cover(doc[offset]),
        "intro": {
            "title": flat(pick(sp1, "h1")),
            "cards": cards,
            "recap_title": flat(pick(sp1, "h2")),
            "recap": parse_columns(intro, "col_label", "col_body"),
        },
        "weeks": [parse_week(doc[offset + 2 + i]) for i in range(5)],
        "vocab": [parse_vocab(doc[offset + 7 + i]) for i in range(3)],
    }


if __name__ == "__main__":
    doc = fitz.open(SRC)
    for offset, lang in ((0, "en"), (10, "zh")):
        data = build(doc, offset, lang)
        path = OUT / f"maddy-09-{lang}.json"
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                        encoding="utf-8")
        w = data["weeks"][0]
        d = w["days"][0]
        print(f"[{lang}] -> {path.name}")
        print(f"   couverture : {data['cover']['name']!r} / {data['cover']['title']!r}")
        print(f"   stats      : {[(s['value'], s['label_lines']) for s in data['cover']['stats']]}")
        print(f"   pied       : {data['cover']['footer']!r}")
        print(f"   anneau     : {data['cover']['ring']!r}")
        print(f"   semaines   : {[x['label'] for x in data['weeks']]}")
        print(f"   S1         : {w['title']!r} | {w['dates']!r} | {len(w['days'])}j")
        print(f"   jour 1     : {d['num']} {d['dow']!r}")
        for t in d["tasks"]:
            print(f"      {t['track']:12} [{t['dur']:>7}] {t['text'][:66]!r}")
        print(f"   cartes     : {[c.get('title') for c in data['intro']['cards']]}")
        print(f"   recap      : {[c['label'] for c in data['intro']['recap']]}")
        for v in data["vocab"]:
            counts = [len(s["rows"]) for s in v["sets"]]
            print(f"   vocab      : {v['title']!r} sets={[s['label'] for s in v['sets']]} "
                  f"lignes={counts}")
        r0 = data["vocab"][0]["sets"][0]["rows"][0]
        print(f"   1re entree : {r0['word']!r} / {r0['pos']!r} / {r0['gloss'][:44]!r}")
