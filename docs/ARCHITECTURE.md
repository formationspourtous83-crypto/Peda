# Studio de production pédagogique Mind Impact : dossier d'architecture

> Statut : version 1.0. Ce document décrit ce qui est **effectivement implémenté**. Les limites sont listées en section 11.

---

## 0. Analyse du besoin (synthèse)

| Besoin exprimé | Traduction technique | Choix structurant |
|---|---|---|
| Saisir peu d'informations et obtenir un pack complet | Un formulaire de 16 champs et un pipeline en 13 étapes | Le pipeline est découpé en étapes indépendantes et sauvegardées |
| Fonctionner en local, sans compétence technique | Application web locale : un double-clic lance le serveur et ouvre le navigateur | Pas de base de données, pas de compilation front (HTML et JavaScript simples) |
| Cohérence objectifs, programme, diapositives, activités, évaluations | Un **modèle de données unique** relie chaque élément aux objectifs par identifiant (`O1`, `S2`…) | Le contrôle qualité vérifie ces liens par calcul et non « à l'œil » |
| Respect du nombre de diapositives et de la durée | Budget de temps et de diapositives calculé par un **moteur déterministe**, jamais par l'IA | L'IA remplit le contenu ; elle ne décide pas de la structure |
| Régénérer une partie sans tout refaire | Chaque élément (diapositive, activité, cas, évaluation) est adressable et régénérable seul | Un instantané de version est créé avant chaque modification |
| Changer de modèle d'IA sans réécrire l'application | Interface `LLMProvider` ; fournisseurs interchangeables par configuration | Mode **hors ligne** intégré (moteur à règles) pour tester sans clé |
| Ne pas inventer de faits | Chaque diapositive porte une nature de contenu (`fait`, `exemple`, `hypothèse`, `fiction`) et chaque cas un drapeau « fictif » | Le contrôle qualité signale les faits à vérifier par un humain |

---

## 1. Architecture fonctionnelle

```
 ┌───────────────┐   ┌────────────────────┐   ┌─────────────────────┐
 │ 1. Saisie     │──▶│ 2. Analyse besoin  │──▶│ 3. Objectifs (Bloom) │
 │ (16 champs)   │   │ + questions        │   └──────────┬──────────┘
 └───────────────┘   │   manquantes       │              ▼
                     └────────────────────┘   ┌─────────────────────┐
                                              │ 4. Programme +      │
          ÉCRAN DE VALIDATION HUMAINE  ◀──────│ architecture des    │
          (l'utilisateur corrige)             │ séquences (durées,  │
                     │                        │ méthodes, budget    │
                     ▼                        │ de diapositives)    │
 ┌──────────────────────────────────────┐     └─────────────────────┘
 │ 5. Production : diapositives + notes,│
 │ activités, cas pratiques,            │
 │ évaluations, documents compl.        │
 └──────────────────┬───────────────────┘
                    ▼
 ┌──────────────────────────────────────┐    ┌──────────────────────┐
 │ 6. Contrôle qualité (18 contrôles,   │──▶ │ 7. Export : PPTX,    │
 │ corrections automatiques, rapport)   │    │ DOCX, PDF, XLSX, ZIP │
 └──────────────────────────────────────┘    └──────────────────────┘
```

La validation humaine du programme (étape 4) est volontaire : c'est le moment où une erreur coûte le moins cher à corriger.

---

## 2. Architecture technique

```
            Navigateur (studio/web/static : HTML + JavaScript)
                          │ HTTP JSON (localhost)
                          ▼
            studio/web/app.py  (FastAPI : routes, tâches en arrière-plan)
                          │
                          ▼
            studio/pipeline.py  (orchestrateur : étapes, progression, reprise)
        ┌─────────┬──────────┴───────────┬─────────────┬──────────────┐
        ▼         ▼                      ▼             ▼              ▼
   pedagogy/   content/               quality/      render/        projects/
   moteur      générateurs            contrôle      PPTX DOCX      stockage,
   pédago.     (règles | IA)          qualité       PDF XLSX ZIP   versions
   (détermin.)    │                                 + templates/
                  ▼
                ai/  (LLMProvider : Anthropic | compatible OpenAI | hors ligne,
                      gestion des prompts, validation JSON, coûts, journal)
```

Règle de dépendance : `render`, `quality` et `pedagogy` ne connaissent **pas** l'IA. Ils travaillent uniquement sur le modèle de données (`studio/models.py`). On peut donc changer de fournisseur d'IA, ou ajouter un format de sortie, sans toucher au reste.

---

## 3. Stack recommandée et arbitrages

| Couche | Choix | Pourquoi | Alternative écartée |
|---|---|---|---|
| Langage | Python 3.11+ | Les meilleures bibliothèques documentaires (pptx, docx, xlsx, pdf) sont en Python | Node.js : bibliothèques PPTX moins complètes |
| Interface | FastAPI et une page HTML/JS sans framework | Zéro compilation, maintenance minimale, s'ouvre dans n'importe quel navigateur | Electron : lourd ; Streamlit : peu adapté à un parcours en 7 écrans avec édition fine |
| Données | Pydantic v2, fichiers JSON par projet | Validation stricte, lisible, sauvegardable, versionnable, aucun serveur de base | SQLite : inutile à ce volume, moins lisible |
| PPTX | python-pptx | Formes natives (schémas, tableaux, matrices) éditables dans PowerPoint | Images : non éditables |
| DOCX | python-docx | Styles natifs, en-têtes, pieds de page | — |
| PDF | reportlab (moteur interne) ; LibreOffice en option pour convertir le PPTX | Aucune dépendance externe obligatoire | Conversion DOCX→PDF imposée : dépend d'un logiciel installé |
| XLSX | openpyxl | Formules natives (barème, moyennes satisfaction) | — |
| IA | SDK officiel `anthropic` (modèle par défaut `claude-opus-5-5`) et fournisseur « compatible OpenAI » générique | Abstraction `LLMProvider` ; le modèle est un paramètre | Coder un fournisseur en dur |
| Tests | pytest | Standard | — |

**Arbitrage majeur.** La **structure** (durées, nombre de séquences, répartition des diapositives, choix des méthodes, alternance théorie/pratique) est calculée par un moteur à règles déterministe. L'IA ne produit que le **contenu**, dans un gabarit JSON validé. Résultat : le nombre de diapositives et la durée sont garantis, les sorties de l'IA sont vérifiables et la régénération partielle est simple.

---

## 4. Structure des dossiers

```
Peda/
├── run.py                      # lancement (ouvre le navigateur)
├── Lancer_Studio.bat / .command / lancer_studio.sh
├── requirements.txt
├── studio/
│   ├── config.py               # réglages (data/config.json + variables d'env.)
│   ├── models.py               # MODÈLE DE DONNÉES UNIQUE
│   ├── pipeline.py             # orchestrateur, progression, régénération partielle
│   ├── ai/
│   │   ├── base.py             # LLMProvider, paramètres, journal, coûts
│   │   ├── providers.py        # Anthropic, compatible OpenAI, fabrique
│   │   ├── prompts.py          # chargement et rendu des templates de prompts
│   │   ├── jsonio.py           # extraction et validation JSON, relance
│   │   └── prompts/*.md        # templates de prompts (modifiables)
│   ├── pedagogy/
│   │   ├── analysis.py         # analyse du besoin, questions manquantes
│   │   ├── objectives.py       # taxonomie de Bloom, verbes opérationnels
│   │   ├── methods.py          # sélection argumentée des méthodes
│   │   └── architect.py        # sessions, séquences, budget temps/diapositives, mise en page
│   ├── content/
│   │   ├── base.py             # interface ContentGenerator
│   │   ├── rules.py            # générateur hors ligne (moteur à règles)
│   │   ├── llm.py              # générateur IA (étape par étape)
│   │   └── standard.py         # contenus normés (questionnaire à chaud, plan d'action)
│   ├── quality/checker.py      # 21 contrôles, corrections auto, score
│   ├── quality/qualiopi.py     # indicateurs Qualiopi couverts par le pack
│   ├── render/
│   │   ├── template.py         # chargement des templates visuels
│   │   ├── blocks.py           # modèle documentaire intermédiaire (titres, tableaux…)
│   │   ├── builders.py         # construit chaque document en blocs
│   │   ├── docx_renderer.py, pdf_renderer.py, pptx_renderer.py, xlsx_renderer.py
│   │   └── exporter.py         # arborescence 01_…10_ + ZIP
│   ├── importers/              # lecture d'un programme PDF et d'un PowerPoint existant
│   ├── projects/store.py       # projets, sauvegarde, versions, restauration, fichier source
│   └── web/app.py + static/    # API et interface
├── templates/mind_impact/template.json   # template visuel par défaut
├── data/                        # projets de l'utilisateur (créé au lancement)
├── demo/                        # projet de démonstration complet
└── tests/
```

---

## 5. Modèle de données (extrait)

```
Project ─ id, name, status, template, versions[], course
Course
 ├─ inputs: TrainingInput        (16 champs saisis)
 ├─ analysis: NeedsAnalysis      (enjeux, profil public, hypothèses, points de vigilance)
 ├─ objectives[]: Objective      (O1… ; verbe, niveau de Bloom, critère mesurable, sous-objectifs)
 ├─ program: Program             (contexte, prérequis, compétences, méthodes, résultats attendus…)
 ├─ sessions[]: Session          (J1-AM… ; durée, horaires)
 ├─ sequences[]: Sequence        (S1… ; objectifs couverts, durée, méthodes, messages clés)
 ├─ slides[]: Slide              (numéro, layout, titre, items/tableau/étapes/quadrants, exemple,
 │                                visuel, consigne, nature du contenu, notes: TrainerNotes)
 ├─ activities[]: Activity       (A1… ; modalité, consigne exacte, déroulé, débrief, critères)
 ├─ cases[]: CaseStudy           (C1… ; fictif=true, niveau, données, correction, grille)
 ├─ evaluations[]: Evaluation    (diagnostique, formative, finale, à chaud ; questions, barème, seuil)
 ├─ documents: Supplementary     (fiche mémo, feuille de route, plan d'action)
 └─ quality: QualityReport       (score, contrôles, corrections, validations humaines)
```

Chaque élément produit référence au moins un objectif (`objective_ids`). C'est ce qui rend la matrice de cohérence calculable.

---

## 6. Flux utilisateur (7 écrans)

1. **Nouvelle formation** : liste des projets, bouton « Nouvelle formation », démonstration.
2. **Paramètres** : formulaire ; à la validation, l'application pose les questions manquantes.
3. **Validation du programme** : objectifs, séquences, durées, méthodes, budget de diapositives, tous modifiables.
4. **Génération** : liste d'étapes ✓ ● ○ mise à jour en direct, coût estimé et journal.
5. **Contrôle qualité** : score, points forts, problèmes, corrections appliquées, validations humaines.
6. **Prévisualisation** : onglets Diapositives, Activités, Cas, Évaluations, Programme ; modifier ou régénérer un élément ; historique des versions.
7. **Export** : génération des fichiers, arborescence, téléchargement du ZIP.

---

## 7. Moteur pédagogique

1. **Analyse** (`analysis.py`) : détecte les champs essentiels manquants ou ambigus (objectifs non mesurables, durée incohérente avec le nombre de diapositives, etc.) et formule les questions.
2. **Objectifs** (`objectives.py`) : classe chaque objectif sur la taxonomie de Bloom à partir du verbe ; reformule les verbes non observables (« comprendre », « connaître », « savoir ») en verbes opérationnels ; ajoute un critère mesurable.
3. **Méthodes** (`methods.py`) : score chaque méthode selon le niveau de Bloom visé, la taille du groupe, la modalité, le niveau, la nature du sujet (savoir-être ou technique) et les méthodes imposées. Chaque choix est **justifié** dans le programme. Cible : 60 à 70 % du temps en pratique.
4. **Architecture** (`architect.py`) :
   - découpe en sessions (demi-journées de 3 h 30 par défaut) ;
   - réserve l'ouverture (accueil, diagnostic) et la clôture (évaluation finale, à chaud, plan d'action) ;
   - répartit les objectifs en séquences de 45 à 120 minutes ;
   - alloue le budget de diapositives au prorata du temps, avec un plancher par séquence ;
   - attribue à chaque diapositive un **gabarit** selon un motif pédagogique (accroche, concept, schéma, exemple, pratique, vérification, synthèse), ce qui garantit la variété visuelle.

---

## 8. Moteur de génération documentaire

Deux étages :

1. **Builders** (`builders.py`) : transforment le modèle `Course` en **blocs documentaires** neutres (titre, paragraphe, liste, tableau, encadré, saut de page).
2. **Renderers** : un même document en blocs est rendu en DOCX (python-docx) **et** en PDF (reportlab). On garantit ainsi la cohérence DOCX/PDF sans dépendre de LibreOffice.

Le PPTX a son propre moteur (`pptx_renderer.py`) : 18 gabarits dessinés en formes natives (processus, matrice 2×2, timeline, tableau, quiz, cas, jeu de rôle…), notes formateur dans la zone de notes de chaque diapositive.

Le XLSX contient le déroulé pédagogique minuté, les QCM avec corrigé et barème calculé, un questionnaire à chaud avec moyennes automatiques, la matrice de cohérence et le rapport qualité.

---

## 9. Système de templates

`templates/<nom>/template.json` : couleurs, polices, logo, pied de page, slogan, couverture, numérotation, lexique de marque (mots à éviter). Créer un nouveau template revient à dupliquer le dossier (l'interface le fait) puis à modifier les valeurs. Les renderers lisent uniquement cet objet.

Le template Mind Impact par défaut utilise une palette **proposée** (bleu nuit, sarcelle, ambre) : elle est à remplacer par la charte officielle si elle existe.

---

## 10. Stratégie de tests

- **Unitaires** : moteur pédagogique (Bloom, budget, sessions), questions manquantes, extraction et validation JSON.
- **Intégration** : pipeline complet en mode hors ligne, puis en mode IA simulé (faux fournisseur renvoyant du JSON, y compris un JSON invalide pour tester la relance).
- **Rendus** : chaque format est réouvert par sa bibliothèque et vérifié (nombre de diapositives, notes présentes, feuilles XLSX, PDF valide).
- **Projets** : création, sauvegarde, rechargement, modification, versions, restauration, régénération partielle.
- **API** : parcours complet via le client de test FastAPI.
- **Démonstration** : `python demo/run_demo.py` produit un pack complet de bout en bout.

---

## 11. Risques et limites

| Risque | Nature | Mesure prise | Reste à faire |
|---|---|---|---|
| Contenu générique en mode hors ligne | Pédagogique | Le moteur à règles produit la structure, les consignes et les évaluations ; les contenus métier sont marqués `[À compléter]` et signalés par le contrôle qualité | Utiliser le mode IA pour un contenu métier réel |
| Hallucinations de l'IA | Pédagogique | Nature du contenu par diapositive, cas marqués fictifs, validation humaine signalée | Relecture experte obligatoire avant diffusion |
| JSON invalide renvoyé par l'IA | Technique | Extraction tolérante, validation Pydantic, relance avec message d'erreur (2 fois) | — |
| Coût de l'IA | Financier | Estimation par appel, plafond par projet, journal | Les tarifs sont dans la configuration et sont à mettre à jour |
| Débordement visuel du texte en PPTX | Technique | Limites de longueur, réduction automatique de la police, contrôle de densité | Vérification visuelle humaine recommandée |
| PDF du PowerPoint | Technique | Conversion via LibreOffice si installé ; sinon PDF « notes formateur » | — |
| Charte Mind Impact | Marque | Palette proposée, modifiable | Fournir logo et couleurs officiels |
| Mode IA non testé contre l'API réelle dans cet environnement | Technique | Testé avec un fournisseur simulé | Premier essai réel avec clé API |

---

## 12. Plan de développement par étapes

| Étape | Contenu | Statut |
|---|---|---|
| 1 | Modèle de données, configuration | fait |
| 2 | Moteur pédagogique (analyse, Bloom, méthodes, architecture) | fait |
| 3 | Générateur hors ligne et contenus normés | fait |
| 4 | Couche IA (fournisseurs, prompts, validation, coûts, journal) et générateur IA | fait |
| 5 | Contrôle qualité | fait |
| 6 | Renderers PPTX, DOCX, PDF, XLSX et exporteur ZIP | fait |
| 7 | Projets, versions, régénération partielle | fait |
| 8 | API et interface en 7 écrans | fait |
| 9 | Tests et démonstration | fait |
| 10 | Trois points de départ : thème seul (objectifs proposés), programme PDF (`importers/pdf_program.py`), PowerPoint existant conservé et enrichi de notes (`importers/pptx_deck.py`) | fait |
| 11 | 10 cas pratiques complets avec rôle de l'animateur (`FacilitatorGuide`), banque complémentaire | fait |
| 12 | QCM de validation 30 à 50 questions : PPTX projetable, DOCX/PDF, corrigé, XLSX à correction automatique | fait |
| 13 | Site de fiches mémo (`render/site_renderer.py`, HTML autonome avec auto-évaluation) | fait |
| 14 | Correspondance Qualiopi (`quality/qualiopi.py`) et dossier de preuves | fait |
| 15 (suivant) | Essai réel avec l'API, éditeur visuel de template, OCR des PDF scannés | à faire |
