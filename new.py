"""Scaffold a new content file from an existing one.

    python3 new.py lucas-11-en                  starts from maddy-09-en.json
    python3 new.py lucas-11-zh --from maddy-09-zh

Copies the structure and blanks out the identity fields with TO_FILL markers,
so no trace of the previous student survives into the new plan. The teaching
content is kept on purpose: it is the starting point you rewrite.
"""
import json, pathlib, sys

sys.stdout.reconfigure(encoding="utf-8")
CONTENT = pathlib.Path(__file__).parent / "content"

args = [a for a in sys.argv[1:] if not a.startswith("--")]
if not args:
    sys.exit("Usage: python3 new.py new-plan-name [--from source-plan]")
name = args[0]
source = args[1] if "--from" in sys.argv and len(args) > 1 else (
    "maddy-09-zh" if name.endswith("-zh") else "maddy-09-en")

src = CONTENT / f"{source}.json"
dst = CONTENT / f"{name}.json"
if not src.exists():
    sys.exit(f"Source plan not found: {src.name}")
if dst.exists():
    sys.exit(f"{dst.name} already exists. Pick another name.")

d = json.loads(src.read_text(encoding="utf-8"))

# clear whatever identifies the student and the period, keep the structure
d["student"] = "TO_FILL student name"
d["plan_label"] = "TO_FILL period"
d["cover"]["watermark"] = "TBD"
d["cover"]["name"] = "TO_FILL"
d["cover"]["title"] = "TO_FILL plan title"
for w in d["weeks"]:
    w["dates"] = "TO_FILL dates"

dst.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")

n_days = sum(len(w["days"]) for w in d["weeks"])
print(f"Created: content/{dst.name}  (copy of {source})")
print(f"Structure kept: {len(d['weeks'])} weeks, {n_days} days, "
      f"{len(d.get('vocab', []))} vocabulary pages\n")
print("Next, in this order:")
print("  1. Search for TO_FILL in the file and replace every occurrence")
print("  2. Rewrite the task texts and the vocabulary")
print(f"  3. python3 build.py {name}")
print(f"  4. python3 check.py {name}")
