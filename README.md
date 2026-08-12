# pdf-factory

Génère les plans mensuels en PDF. Le visuel est figé dans `template/`, le
contenu vit dans `content/`. Pour un nouvel élève ou un nouveau mois, on ne
touche jamais au template.

## Installation, une fois par machine

Windows :

```
pip install jinja2 playwright pymupdf
playwright install chromium
```

macOS (les commandes sont `python3` et `pip3`) :

```
pip3 install jinja2 playwright pymupdf
python3 -m playwright install chromium
```

Puis, sur toute nouvelle machine :

```
python check_fonts.py
```

## Polices

Le gabarit a été calé avec Calibri pour le texte, Verdana pour les titres et
Microsoft YaHei pour le chinois. Deux machines qui résolvent les mêmes polices
produisent des PDF identiques. Sinon la mise en page reste correcte, mais les
retours à la ligne changent, donc la hauteur des blocs aussi.

Sur macOS, sans rien installer, Chromium prend Helvetica Neue pour le texte et
PingFang SC pour le chinois. Pour aligner une machine macOS sur une machine
Windows :

1. **Carlito**, obligatoire. Police libre, métriquement identique à Calibri,
   donc les retours à la ligne deviennent identiques. C'est celle qui compte,
   elle porte tout le texte des pages semaine.
   Télécharger sur <https://fonts.google.com/specimen/Carlito>, ouvrir les
   fichiers `.ttf`, cliquer « Installer ».
2. **Noto Sans SC**, seulement si tu veux que le chinois corresponde aussi.
   Dans ce cas il faut l'installer sur les deux machines, car aucune police
   CJK n'est commune à Windows et macOS par défaut.
   <https://fonts.google.com/noto/specimen/Noto+Sans+SC>

Verdana est présente sur macOS comme sur Windows, les titres n'ont donc rien
à faire.

`check_fonts.py` dit exactement quelle police sera utilisée pour chaque pile,
et signale les écarts avec la machine de référence. Il sort en code 1 si un
écart est trouvé.

## Utilisation quotidienne

```
python validate.py tom-11-en       # le contenu est-il complet
python build.py tom-11-en          # un seul plan
python build.py                    # tous les content/*.json
python check.py tom-11-en          # controle de sante du PDF produit
python check_fonts.py              # quelles polices seront utilisees
```

Sur macOS, remplacer `python` par `python3`.

Les PDF sortent dans `out/`.

## Vérifier que le gabarit tient

Deux jeux de test volontairement différents du contenu réel : `test-demo-en`
et `test-demo-zh`. Autre élève, accents dans le nom, 3 semaines au lieu de 5,
des semaines de 5, 3 et 2 jours, un jour à 4 pistes au lieu de 3, une piste
inventée, un texte long qui passe sur 3 lignes, des sets de vocabulaire de
tailles inégales, et une page vocabulaire sans note. Les deux langues sont
couvertes, parce que `lang: "zh"` emprunte un chemin différent : autre pile
de polices et deux ajustements de hauteur CJK.

```
python build.py test-demo-en
python check.py test-demo-en
python build.py test-demo-zh
python check.py test-demo-zh
```

`check.py` ne juge pas le style. Il détecte ce qui casse en pratique : format
autre que A4, page vide, texte qui dépasse la gouttière à droite ou à gauche,
texte qui descend trop bas, numéro de page incohérent avec le rang réel de la
page. Il sort en code 1 si un problème est trouvé, donc il s'enchaîne dans un
script.

## Nouvel élève, de bout en bout

Trois étapes, deux minutes.

**1. Obtenir le contenu.** Ouvrir `PROMPT.md`, copier le prompt, remplir les
crochets (élève, mois, pistes, nombre de semaines, diagnostic, objectif),
envoyer à Claude avec `content/maddy-09-en.json` en pièce jointe ou dans le
knowledge d'un Project. Un seul tour de conversation suffit.

**2. Enregistrer.** Coller la réponse dans un nouveau fichier de `content/`,
par exemple `content/tom-11-en.json`. Le nom du fichier n'influence pas le
rendu, il sert juste à retrouver le plan.

**3. Construire.**

```
python validate.py tom-11-en
python build.py tom-11-en
python check.py tom-11-en
```

Le PDF sort dans `out/tom-11-en.pdf`.

`validate.py` refuse un contenu incomplet et indique le chemin exact du champ
fautif, par exemple `weeks[2].days[4].tasks[1].dur : champ absent`. En cas
d'erreur, renvoyer le message à Claude tel quel, il corrige en un tour.
`build.py` lance cette validation lui-même et ne construit rien si le contenu
est invalide, donc il n'y a pas de risque de sortir un PDF avec des trous.

Pour une version dans l'autre langue, même démarche avec `lang` à `"zh"`, et
un nom de fichier distinct comme `tom-11-zh.json`.

Pour un plan très proche d'un plan existant, copier le fichier et n'éditer que
ce qui change, c'est plus rapide que de repasser par Claude.

## Structure d'un fichier de contenu

```
lang         "en" ou "zh". Bascule la pile de polices (CJK si zh).
student      nom affiché en en-tête des pages intérieures
plan_label   sous-titre d'en-tête, par exemple "September plan"
cover        watermark, name, title, subtitle[], stats[], footer, ring
intro        title, cards[3], recap_title, recap[3]
weeks[]      label, title, dates, days[] -> num, dow, tasks[] -> track, text, dur
vocab[]      title, header, note, sets[] -> label, rows[] -> word, pos, gloss
```

Le nombre de semaines, de jours, de sets et de lignes est libre, le gabarit
s'adapte. La sortie fait 10 pages : couverture, page de méthode, 5 semaines,
3 pages de référence vocabulaire.

## Fichiers

```
template/base.html    gabarit Jinja2, aucun texte en dur
template/style.css    tout le visuel, cotes relevées au point sur le modèle
content/*.json        le contenu, un fichier par plan et par langue

new.py                initialise un nouveau fichier de contenu
validate.py           valide le schéma et signale les champs manquants
build.py              rend le HTML puis imprime en PDF via Chromium
check.py              contrôle le PDF produit: débordements, pagination
check_fonts.py        dit quelles polices Chromium utilisera vraiment
extract_from_pdf.py   one-shot, a servi à récupérer le contenu du PDF modèle

PROMPT.md             le prompt à donner à Claude pour rédiger un plan
samples/              deux PDF de référence, pour comparaison
out/                  sorties, régénérables, non versionnées
```

## Écarts assumés par rapport au modèle

Trois différences sont volontaires, parce que le modèle est incohérent sur
ces points :

1. **Bandeau des semaines.** Dans le modèle, les semaines 2 et 3 ont un
   bandeau de 62,2pt au lieu de 42,8, parce que le libellé y passe sur deux
   lignes, ce qui décale leur carte de 19,6pt. Ici tous les bandeaux ont la
   même hauteur.
2. **Page « How This Plan Works ».** Le modèle y superpose deux fois le
   paragraphe de la troisième carte, un calque blanc sur un calque vert pâle.
   La version générée n'en garde qu'un.
3. **Titres.** Ils sont alignés à droite sur la gouttière, ce qui les rend
   corrects quelle que soit la longueur du texte et la langue.

Fidélité mesurée sur les 20 pages du modèle, en comparant la position de
chaque ligne de texte : 84% des lignes à moins de 3pt en anglais, 71% en
chinois, avec un écart maximal de 2pt sur la couverture et les pages
vocabulaire. Les écarts résiduels viennent de la hauteur de ligne CJK et
d'un retour à la ligne qui diffère sur la page 3.

## Notes

- Le contenu a été extrait du PDF, pas du docx converti, dont le chinois
  était partiellement corrompu (caractères mappés vers le bloc Kangxi
  Radicals) et la mise en page réduite à 420 zones de texte flottantes.
- Les cases à cocher sont des bordures CSS, elles ne peuvent pas être
  rognées comme dans le docx.
- Les numéros de page sont gérés par le gabarit, pas par Chromium, pour
  rester cohérents avec le modèle.
- Une glose de vocabulaire est prévue pour tenir sur une ligne. Un texte
  plus long débordera de la ligne de 20,25pt.
