# Tâche : diapositives et notes formateur de la séquence {{ seq.id }}

Formation : {{ title }} — public : {{ audience }}{% if sector %} — secteur : {{ sector }}{% endif %} — style visuel : {{ visual_style }}.
Séquence {{ seq.id }} « {{ seq.title }} » ({{ seq.duration_min }} min). Messages clés : {{ seq.key_messages | join(' ; ') }}
Objectifs : {% for o in objectives %}{{ o.id }} {{ o.text }}{% if not loop.last %} ; {% endif %}{% endfor %}

Activités liées (déjà rédigées) :
```json
{{ activities }}
```

Diapositives à produire (identifiants, gabarits et minutage FIXES) :
```json
{{ skeleton }}
```
{% if previous_titles %}Titres déjà utilisés ailleurs (ne pas répéter) : {{ previous_titles | join(' | ') }}{% endif %}

Champs par gabarit (les autres champs restent vides) :
- `section` : title (titre de séquence), subtitle, items (2 à 3 enjeux de la séquence).
- `question` : title, items (1 question d'accroche concrète, ancrée dans une situation réelle), instruction.
- `bullets` : title, items (3 à 5 puces de moins de 110 caractères).
- `two_columns` : title, column_titles (2), columns (2 listes de 2 à 4 éléments).
- `table` : title, table (1re ligne = en-têtes, 3 à 4 colonnes, 2 à 5 lignes, cellules courtes).
- `matrix` : title, axis_labels [axe horizontal, axe vertical], quadrants (exactement 4 : title + text court).
- `process` : title, items (3 à 6 étapes : « Étape : précision courte »).
- `timeline` : title, items (3 à 6 jalons « Moment : action »).
- `example` : title, example (cas concret, 3 à 5 phrases), items (2 à 3 enseignements).
- `exercise` / `roleplay` / `case` : title, instruction (consigne affichée, reprise de l'activité), items (étapes courtes).
- `quiz` : title, items (1 question), options (3 ou 4), correct (indice(s) des bonnes réponses, à partir de 0). Distracteurs plausibles : erreurs réellement fréquentes.
- `synthesis` : title, items (3 à 5 points à retenir, formulés comme des actions).
- `cover`, `agenda`, `objectives`, `closing` : title, subtitle, items si utile.
Pour toutes : `visual` (suggestion visuelle précise), `nature` (fait / exemple / hypothese / fiction / pedagogique).

Notes formateur (`notes`) pour CHAQUE diapositive : `script` (ce que le formateur dit, 3 à 6 phrases à la première personne), `introduction`, `key_points`, `examples`, `questions` (à poser au groupe), `expected_answers`, `pitfalls` (erreurs d'animation ou contresens à éviter), `transition` (phrase vers la diapositive suivante).

Schéma :
```json
{"slides": [{"id": "S2-1", "title": "", "subtitle": "", "items": [], "column_titles": [], "columns": [], "table": [], "quadrants": [{"title": "", "text": ""}], "axis_labels": [], "options": [], "correct": [], "example": "", "visual": "", "instruction": "", "nature": "pedagogique",
  "notes": {"script": "", "introduction": "", "key_points": [], "examples": [], "questions": [], "expected_answers": [], "pitfalls": [], "transition": ""}}]}
```
