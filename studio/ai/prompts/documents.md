# Tâche : documents complémentaires

Formation : {{ title }} — public : {{ audience }}.
Séquences et messages clés :
{% for s in sequences %}- {{ s.title }} : {{ s.key_messages | join(' ; ') }}
{% endfor %}
Concepts ou outils : {{ concepts | join(', ') if concepts else 'aucun imposé' }}

Produis :
- `memo` : fiche mémo d'une page : 3 à 6 sections, 2 à 4 points chacune, formulés comme des réflexes d'action.
- `glossary` : 4 à 10 termes indispensables [terme, définition en une phrase] (aucun terme évident).
- `roadmap` : feuille de route post-formation, 4 étapes (J+7, J+30, J+60, J+90) avec action concrète et indicateur observable.

Schéma :
```json
{"memo": [{"title": "", "points": [""]}], "glossary": [["", ""]], "roadmap": [{"horizon": "J+7", "action": "", "indicator": ""}]}
```
