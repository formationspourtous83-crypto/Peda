# Tâche : évaluations diagnostique et finale

Formation : {{ title }} — public : {{ audience }} — niveau {{ level }}.
Objectifs :
{% for o in objectives %}- {{ o.id }} ({{ o.bloom_label }}) : {{ o.text }} — critère : {{ o.criterion }}
{% endfor %}
Messages clés enseignés : {{ key_messages | join(' ; ') }}

Produis :
- `diagnostic` : 4 à 6 questions de connaissances ou de pratique (type `qcm` ou `vrai_faux`, avec `correct`) qui situent le niveau initial, chacune liée à un `objective_id`.
- `final` : évaluation finale qui mesure RÉELLEMENT chaque objectif : au moins 2 questions par objectif. QCM (`qcm` ou `qcm_multiple`) pour les niveaux mémoriser/comprendre/appliquer, questions `ouverte` (mise en situation) pour analyser/évaluer/créer. Pour chaque question : `explanation` (corrigé argumenté), `expected_answer` pour les questions ouvertes, `points`. Les distracteurs sont des erreurs réellement fréquentes, jamais absurdes.
- `grading` : barème (comment noter les questions ouvertes) et `pass_threshold` (en %, en général 70).

Schéma :
```json
{"diagnostic": [{"type": "qcm", "text": "", "options": [""], "correct": [0], "explanation": "", "objective_id": "O1"}],
 "final": [{"type": "qcm", "text": "", "options": [""], "correct": [0], "explanation": "", "expected_answer": "", "objective_id": "O1", "points": 1}],
 "grading": [""], "pass_threshold": 70}
```
