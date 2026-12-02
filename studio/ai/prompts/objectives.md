# Tâche : proposition d'objectifs pédagogiques

Formation : {{ title }} — public : {{ audience or "non précisé" }} — durée : {{ hours }} h — niveau : {{ level }}{% if sector %} — secteur : {{ sector }}{% endif %}.
{% if context %}Contexte : {{ context }}{% endif %}
{% if outline %}Contenus prévus : {{ outline | join(' ; ') }}{% endif %}
{% if source %}Extrait du document fourni (s'il contient des objectifs, reprends-les fidèlement en les rendant opérationnels) :
```text
{{ source }}
```
{% endif %}

Propose exactement {{ n }} objectifs opérationnels :
- chacun commence par un verbe d'action observable à l'infinitif (rédiger, conduire, analyser, choisir, concevoir…), jamais « comprendre », « connaître », « savoir » ou « maîtriser » ;
- ils suivent une progression (du plus simple au plus complexe) et sont atteignables dans la durée ;
- ils décrivent ce que le participant fera en situation de travail, avec le bénéfice métier visible ;
- moins de 140 caractères chacun.

Schéma :
```json
{"objectives": [""]}
```
