# Prompt à copier dans Claude pour un nouvel élève

Un seul message, une seule réponse. Attache `content/maddy-09-en.json` à la
conversation, ou mets-le dans le knowledge d'un Project une fois pour toutes.

Remplace ce qui est entre crochets, puis envoie.

---

Tu produis le contenu d'un plan mensuel pour un élève, au format JSON strict,
avec exactement la même structure et les mêmes noms de champs que le fichier
d'exemple joint. Ne produis que le JSON, sans commentaire, sans préambule,
sans bloc de code autour.

Élève : [Prénom Nom]
Mois : [Novembre 2026]
Langue : [en]
Pistes quotidiennes : [Vocabulary, TOEFL, Applications]
Minutes par piste : [10]
Nombre de semaines : [4]
Jours couverts : [du lundi 2 au vendredi 27 novembre]

Diagnostic de départ : [ce que l'élève maîtrise, ce qui bloque]
Objectif du mois : [le résultat visé, chiffré si possible]
Ce qui vient du mois précédent : [3 points pour la colonne récap]
Vocabulaire : [30 mots, 3 sets de 10, thème si pertinent]

Contraintes de format à respecter :
- `lang` vaut "en" ou "zh", rien d'autre
- `intro.cards` contient exactement 3 entrées, `intro.recap` exactement 3
- `cover.stats` contient 3 entrées, chaque `label_lines` fait au maximum
  2 lignes courtes
- chaque journée a de 1 à 5 pistes, jamais plus
- chaque `gloss` de vocabulaire fait moins de 95 caractères, il doit tenir
  sur une ligne
- `dur` s'écrit comme dans l'exemple, par exemple "10 min"
- `vocab[].note` peut être une chaîne vide sur les pages sans note

---

## Après avoir reçu la réponse

1. Enregistrer le JSON dans `content/`, par exemple
   `content/tom-11-en.json`. Le nom du fichier n'a aucune importance pour le
   rendu, il sert juste à retrouver le plan.
2. Valider, construire, contrôler :

```
python validate.py tom-11-en
python build.py tom-11-en
python check.py tom-11-en
```

Sur macOS, `python3` au lieu de `python`.

`validate.py` dit quel champ manque, avec son chemin exact. S'il y a une
erreur, on renvoie le message à Claude tel quel, il corrige en un tour.
