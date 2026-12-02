# Tâche : activités et cas pratiques de la séquence {{ seq.id }}

Formation : {{ title }} — public : {{ audience }}{% if sector %} — secteur : {{ sector }}{% endif %} — {{ participants }} participants — modalité : {{ modality }}.
{% if context %}Contexte : {{ context }}{% endif %}

Séquence {{ seq.id }} « {{ seq.title }} » ({{ seq.duration_min }} min, méthodes : {{ seq.methods | join(', ') }}).
Messages clés : {{ seq.key_messages | join(' ; ') }}
Objectifs visés :
{% for o in objectives %}- {{ o.id }} ({{ o.bloom_label }}) : {{ o.text }} — critère : {{ o.criterion }}
{% endfor %}

Squelettes FIXES à remplir (garde `id`, modalité et durée) :
```json
{{ skeleton }}
```

Pour chaque activité : `title`, `goal`, `organisation`, `instruction` (consigne exacte lue aux participants, avec durée et livrable), `materials`, `steps` (déroulé minuté dont la somme = durée), `expected_output`, `restitution`, `debrief` (questions de débrief précises), `key_takeaways`, `success_criteria` (observables, liés aux critères des objectifs).

Pour chaque cas (s'il y en a) — ce sont des mises en situation COMPLÈTES, jouables sans préparation supplémentaire : situation professionnelle réaliste pour ce public, différente des autres cas de la séquence (autre contexte, autre difficulté). `company` et `characters` sont FICTIFS et doivent le dire (« entreprise fictive »). Données chiffrées cohérentes entre elles et présentées comme fictives. `solution` = corrigé détaillé (étapes et éléments attendus). `levels` = 2 niveaux (découverte, expert) avec variation. Pour un jeu de rôle : `roles` (acteur, interlocuteur avec attitude et objections précises, observateur) et une grille dans `evaluation_criteria`.
`steps` = déroulé côté participants. `facilitator` = rôle de l'animateur : `preparation` (matériel, groupes, rôles), `launch` (phrase exacte de lancement), `timeline` (déroulé minuté côté animateur, somme = durée), `posture` (ce qu'il fait et ne fait pas pendant l'exercice), `observation_points` (comportements à observer), `relaunch_questions` (relances si le groupe bloque), `debrief_questions` (questions de débrief, de l'observé vers le transfert au poste), `pitfalls` (erreurs d'animation), `adaptation` (variante pour niveau débutant / expert, distanciel, participant en situation de handicap).

Schéma :
```json
{"activities": [{"id": "A1", "title": "", "goal": "", "organisation": "", "instruction": "", "materials": [""], "steps": [""], "expected_output": "", "restitution": "", "debrief": "", "key_takeaways": [""], "success_criteria": [""]}],
 "cases": [{"id": "C1", "title": "", "context": "", "company": "", "characters": [""], "problem": "", "data": [""], "constraints": [""], "goal": "", "participant_instruction": "", "deliverable": "", "steps": [""], "solution": [""], "debrief": "", "evaluation_criteria": [""], "levels": [{"level": "découverte", "variation": "", "extra_constraints": [""]}], "roles": [""],
   "facilitator": {"preparation": [""], "launch": "", "timeline": [""], "posture": [""], "observation_points": [""], "relaunch_questions": [""], "debrief_questions": [""], "pitfalls": [""], "adaptation": [""]}}]}
```
