"""Cree un nouveau fichier de contenu a partir d'un existant.

    python new.py lucas-11-en                  part de maddy-09-en.json
    python new.py lucas-11-zh --from maddy-09-zh

Copie la structure et remplace les champs d'identite par des marqueurs A_REMPLIR,
pour qu'aucune information de l'eleve precedent ne traine dans le nouveau plan.
Le contenu pedagogique est conserve: il sert de point de depart a reecrire.
"""
import json, pathlib, sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = pathlib.Path(__file__).parent
CONTENT = HERE / "content"

args = [a for a in sys.argv[1:] if not a.startswith("--")]
if not args:
    sys.exit('Usage: python new.py nom-du-nouveau-plan [--from modele]')
name = args[0]
source = args[1] if "--from" in sys.argv and len(args) > 1 else (
    "maddy-09-zh" if name.endswith("-zh") else "maddy-09-en")

src = CONTENT / f"{source}.json"
dst = CONTENT / f"{name}.json"
if not src.exists():
    sys.exit(f"Modele introuvable: {src.name}")
if dst.exists():
    sys.exit(f"{dst.name} existe deja. Choisis un autre nom.")

d = json.loads(src.read_text(encoding="utf-8"))

# on vide ce qui identifie l'eleve et la periode, on garde la structure
d["student"] = "A_REMPLIR nom de l'eleve"
d["plan_label"] = "A_REMPLIR periode"
d["cover"]["watermark"] = "A_R"
d["cover"]["name"] = "A_REMPLIR"
d["cover"]["title"] = "A_REMPLIR titre du plan"
for w in d["weeks"]:
    w["dates"] = "A_REMPLIR dates"

dst.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")

n_days = sum(len(w["days"]) for w in d["weeks"])
print(f"Cree: content/{dst.name}  (copie de {source})")
print(f"Structure reprise: {len(d['weeks'])} semaines, {n_days} jours, "
      f"{len(d.get('vocab', []))} pages de vocabulaire\n")
print("A faire, dans cet ordre:")
print("  1. Chercher A_REMPLIR dans le fichier et remplacer")
print("  2. Reecrire les textes des taches et du vocabulaire")
print(f"  3. python build.py {name}")
print(f"  4. python check.py {name}")
