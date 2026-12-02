# Tâche : notes formateur du support fourni, séquence {{ seq.id }}

Formation : {{ title }} — public : {{ audience }}.
Séquence {{ seq.id }} « {{ seq.title }} » ({{ seq.duration_min }} min). Messages clés : {{ seq.key_messages | join(' ; ') }}
Objectifs : {% for o in objectives %}{{ o.id }} {{ o.text }}{% if not loop.last %} ; {% endif %}{% endfor %}

Le PowerPoint a été fourni par le client : son contenu visible NE DOIT PAS être modifié. Rédige uniquement les notes formateur de chaque diapositive, en t'appuyant sur son contenu et sur les notes existantes (conserve leurs informations utiles).

Diapositives (identifiants et ordre FIXES) :
```json
{{ slides }}
```

Activités à lancer dans cette séquence (la transition de la dernière diapositive de la séquence doit annoncer la première activité) :
```json
{{ activities }}
```

Pour chaque diapositive, `notes` : `script` (ce que le formateur dit, 3 à 6 phrases à la première personne), `introduction`, `key_points`, `examples` (illustrations fictives présentées comme telles), `questions` (à poser au groupe), `expected_answers`, `pitfalls`, `transition`.

Schéma :
```json
{"slides": [{"id": "S2-1", "notes": {"script": "", "introduction": "", "key_points": [""], "examples": [""], "questions": [""], "expected_answers": [""], "pitfalls": [""], "transition": ""}}]}
```
