# Tâche : fiches mémo du site participant

Formation : {{ title }} — public : {{ audience }}.
Ces fiches sont publiées sur un mini-site que les participants consultent APRÈS la formation, au poste de travail, en 2 minutes.

Thèmes (une fiche par thème, mêmes `id`, même ordre) :
```json
{{ groups }}
```

Pour chaque fiche :
- `title` : court et parlant (moins de 60 caractères) ;
- `essential` : l'essentiel en 2 phrases maximum ;
- `key_points` : 3 à 5 points à retenir, formulés comme des réflexes d'action ;
- `how_to` : 3 à 6 étapes concrètes « comment faire » ;
- `pitfalls` : 2 à 4 pièges fréquents à éviter ;
- `example` : une situation type (fictive, à présenter comme telle) en 2 à 3 phrases ;
- `action` : un défi concret à réaliser dans la semaine ;
- `keywords` : 3 à 6 mots-clés pour la recherche.
Aucun fait, chiffre ou référence inventé. Bénéfices métier avant les outils.

Schéma :
```json
{"cards": [{"id": "F1", "title": "", "essential": "", "key_points": [""], "how_to": [""], "pitfalls": [""], "example": "", "action": "", "keywords": [""]}]}
```
