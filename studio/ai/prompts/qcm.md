# Tâche : QCM de validation des compétences pour l'objectif {{ o.id }}

Formation : {{ title }} — public : {{ audience }} — niveau {{ level }}.
Objectif {{ o.id }} ({{ o.bloom_label }}) : {{ o.text }} — critère de réussite : {{ o.criterion }}
Messages clés enseignés : {{ key_messages | join(' ; ') }}
{% if slide_points %}Contenus des diapositives : {{ slide_points | join(' ; ') }}{% endif %}
{% if glossary %}Glossaire : {% for g in glossary %}{{ g[0] }} = {{ g[1] }}{% if not loop.last %} ; {% endif %}{% endfor %}{% endif %}
{% if previous %}Questions déjà posées sur les autres objectifs (ne pas les répéter) : {{ previous | join(' | ') }}{% endif %}

Rédige exactement {{ n }} questions qui VALIDENT la compétence (pas la mémoire) :
- au moins la moitié sont des mises en situation courtes (« Un collègue vous demande… Que faites-vous ? ») ;
- `qcm` : exactement 4 options, une seule bonne réponse ; `qcm_multiple` : 4 ou 5 options, 2 ou 3 bonnes réponses, et l'énoncé le précise ; `vrai_faux` : options ["Vrai", "Faux"] (20 % maximum) ;
- distracteurs plausibles : erreurs réellement fréquentes du public, jamais absurdes ni humoristiques ; longueur des options homogène ; la bonne réponse n'est pas toujours à la même position ;
- `explanation` : pourquoi la bonne réponse est juste ET pourquoi le distracteur le plus tentant est faux (2 phrases) ;
- `difficulty` : facile, moyen ou difficile (environ 30 / 50 / 20 %) ;
- aucun chiffre, aucune étude, aucune référence inventés.

Schéma :
```json
{"questions": [{"type": "qcm", "text": "", "options": ["", "", "", ""], "correct": [0], "explanation": "", "difficulty": "moyen"}]}
```
