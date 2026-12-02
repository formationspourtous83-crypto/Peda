# Tâche : analyse du besoin, objectifs et programme

Données saisies :
```json
{{ inputs }}
```

Architecture calculée (durées et séquences FIXES, ne pas les modifier) :
```json
{{ architecture }}
```

{% if source %}Document source fourni par le client ({{ "programme PDF" if source_mode == "pdf" else "PowerPoint existant" }}) : respecte ses contenus, son vocabulaire et son périmètre ; ne les contredis pas.
```text
{{ source }}
```
{% endif %}
Objectifs déjà structurés (taxonomie de Bloom) :
```json
{{ objectives }}
```

Produis :
- `analysis` : synthèse du besoin (2 phrases), 2 à 4 enjeux métier concrets, profil du public, prérequis réalistes, points de vigilance pédagogiques.
- `objectives` : pour CHAQUE objectif (mêmes `id`) : `text` (reformulation éventuelle, verbe d'action observable, conserve le sens), 2 à 3 sous-objectifs opérationnels mesurables, un `criterion` observable de réussite, la `competency` développée.
- `program` : `context` (3 à 4 phrases), 1 à 2 `general_objectives`, `competencies`, `expected_results` (bénéfices concrets en situation de travail), `resources`.
- `sequences` : pour CHAQUE séquence (mêmes `id`) : un `title` court et parlant (moins de 70 caractères ; les séquences « partie 1/2 » d'un même objectif doivent avoir des titres distincts qui marquent la progression), 2 à 4 `key_messages` (contenus réellement enseignés, précis, non génériques).

Schéma JSON attendu :
```json
{"analysis": {"summary": "", "stakes": [""], "audience_profile": "", "prerequisites": [""], "vigilance": [""]},
 "objectives": [{"id": "O1", "text": "", "operational": [""], "criterion": "", "competency": ""}],
 "program": {"context": "", "general_objectives": [""], "competencies": [""], "expected_results": [""], "resources": [""]},
 "sequences": [{"id": "S1", "title": "", "key_messages": [""]}]}
```
