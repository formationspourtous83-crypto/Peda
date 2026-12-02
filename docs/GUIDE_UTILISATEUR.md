# Guide d'utilisation : Studio pédagogique Mind Impact

> L'IA qui transforme le travail

Ce guide explique, étape par étape, comment produire une formation complète avec le studio, selon votre point de départ.

---

## 0. Avant la première utilisation (une seule fois)

1. Installez Python 3.11 ou plus récent depuis https://www.python.org/downloads/ (sous Windows, cochez « Add Python to PATH »).
2. Double-cliquez sur `Lancer_Studio.bat` (Windows) ou `Lancer_Studio.command` (Mac). Le navigateur s'ouvre sur le studio.
3. **Recommandé** : cliquez sur **⚙ Réglages** en haut à droite, choisissez « Anthropic (Claude) », collez votre clé API, puis **Enregistrer**.
   - Avec une clé : tous les contenus (cas, QCM, fiches, notes) sont rédigés puis contrôlés.
   - Sans clé : la structure, le déroulé, les consignes, le rôle de l'animateur et les grilles sont complets, mais les contenus métier sont marqués « [À compléter] ».
4. Pour voir un résultat sans clé, cliquez sur **Ouvrir la démonstration** depuis l'accueil.

---

## 1. Possibilité 1 : je donne un thème, une durée et un public

1. Accueil → carte **1. Je donne un thème** → **Commencer**.
2. Carte « L'essentiel » : renseignez
   - le **thème** (ex. : « Conduire des entretiens annuels efficaces ») ;
   - la **durée totale en heures** (le nombre de jours s'ajuste seul) ;
   - le **public** (ex. : « managers de proximité de PME industrielles ») ;
   - le **nombre de diapositives** du PowerPoint.
3. Carte « Livrables » : réglez le nombre de **cas pratiques** (10 par défaut) et de **questions de QCM** (de 30 à 50).
4. Carte « Objectifs » : laissez vide pour que le studio les propose, ou saisissez-les (un par ligne, avec un verbe d'action).
5. Facultatif : ouvrez « Précisions » (niveau, effectif, secteur, contexte…) et « Informations Qualiopi » (tarif, délai d'accès, lieu, contact, référent handicap).
6. Laissez cochée **Valider le programme avant la production**, puis cliquez sur **Concevoir la formation →**.
7. Si le studio affiche « Avant de lancer », lisez les remarques, corrigez si besoin, puis cliquez sur **C'est noté, lancer la conception**.
8. Écran **Programme** : relisez les objectifs proposés, les titres et messages clés des séquences. Corrigez directement dans les champs, puis **Valider et produire les livrables →**.
9. Patientez pendant la production (chaque étape s'affiche). Vous arrivez sur l'écran **Livrables**.

## 2. Possibilité 2 : je donne mon programme en PDF

1. Accueil → glissez le PDF sur la carte **2. J'ai un programme PDF** (ou cliquez dessus pour le choisir).
2. Le studio lit le programme et pré-remplit : titre, objectifs, public, durée, jours, effectif, modalité, contenus, tarif et délai d'accès.
3. Le bandeau en haut indique ce qui a été trouvé et **ce qui manque**. Vérifiez et complétez, puis suivez les étapes 6 à 9 de la possibilité 1.
4. Les contenus du programme servent de messages clés aux séquences : le pack respecte votre programme.

> Limite : un PDF scanné (image) ne contient pas de texte lisible. Exportez le programme depuis Word en PDF.

## 3. Possibilité 3 : je donne un PowerPoint déjà réalisé

1. Accueil → glissez le fichier `.pptx` sur la carte **3. J'ai déjà un PowerPoint**.
2. Le studio lit chaque diapositive (titre, textes, notes existantes). Le nombre de diapositives est celui de votre fichier.
3. **Indiquez la durée réelle** de la formation et vérifiez le public et les objectifs (repris de la diapositive « Objectifs » si elle existe), puis lancez.
4. Votre support **n'est pas modifié**. À l'export, vous obtenez :
   - une copie de l'original ;
   - une copie **avec notes formateur** ajoutées sous chaque diapositive (les notes d'origine sont conservées) ;
   - tous les autres livrables, construits autour de votre support.

---

## 4. Écran Livrables : contrôler et ajuster

| Onglet | Contenu | Actions |
|---|---|---|
| Déroulé | Scénario minuté : horaires, séquences, contenus, méthodes, activités, diapositives, cas | Lecture |
| PowerPoint | Chaque diapositive et ses notes formateur | Modifier, cocher puis « Régénérer la sélection » |
| Cas pratiques | 10 cas : situation, consignes, déroulé, **rôle de l'animateur** (préparation, lancement, déroulé minuté, posture, points d'observation, relances, débrief, adaptations), corrigé, niveaux | Modifier, régénérer par séquence ou tous |
| QCM | 30 à 50 questions, bonne réponse, explication, objectif et difficulté | Modifier, régénérer |
| Site fiches mémo | Aperçu du site participant | Ouvrir en plein écran, modifier une fiche, régénérer |
| Qualiopi | Indicateurs couverts, partiels, à fournir, hors périmètre | Compléter les informations manquantes |

Une **version** est enregistrée avant chaque modification : onglet **Versions** → **Restaurer**.

L'écran **Qualité** donne un score sur 100, la liste des contrôles et la matrice objectifs × séquences × activités × évaluations × QCM.

---

## 5. Exporter

1. **Exporter les fichiers →** puis **Générer les fichiers**.
2. **⬇ Télécharger le ZIP**. Les fichiers sont classés :

| Dossier | Fichiers |
|---|---|
| 01_PROGRAMME | Programme (Word, PDF) et, si fourni, votre PDF d'origine |
| 02_POWERPOINT | Support (PPTX, PDF si LibreOffice est installé) |
| 03_NOTES_FORMATEUR | **Déroulé pédagogique** (Word, PDF paysage, Excel), guide d'animation |
| 05_CAS_PRATIQUES | Cas (version participant) et **guide de l'animateur** |
| 06_EVALUATIONS | Diagnostique, finale, à chaud ; **QCM** en PowerPoint projetable, Word/PDF et Excel à correction automatique |
| 08_CORRIGES | Corrigés des évaluations, du QCM et des cas |
| 11_SITE_FICHES_MEMO | `index.html` : le site participant |
| 12_DOSSIER_QUALIOPI | Dossier de preuves par indicateur |

### Utiliser le QCM
- **En salle** : projetez `QCM_validation_competences.pptx` (bonne réponse et explication dans les notes de chaque diapositive).
- **Sur papier** : imprimez `QCM_validation_competences.pdf`.
- **Correction** : dans `QCM_correction_automatique.xlsx`, onglet « Saisie des réponses », tapez les lettres cochées (ex. `B` ou `A,C`). L'onglet « Résultats » calcule le score, la validation (seuil 70 %) et le taux de réussite par objectif.

### Diffuser le site des fiches mémo
`index.html` est un fichier unique qui fonctionne sans connexion. Envoyez-le par courriel, déposez-le sur votre intranet ou votre LMS, ou sur un hébergeur de pages statiques. Les participants y trouvent les fiches, le glossaire, une auto-évaluation de 10 questions tirées du QCM et leur feuille de route.

---

## 6. Qualiopi : ce que le studio fait et ne fait pas

- **Fait** : il rattache chaque pièce du pack aux indicateurs liés à la conception (1, 4, 5, 6, 8, 9, 10, 11, 12, 19, 26, 30, 32) et liste ce qui reste à fournir.
- **Ne fait pas** : il ne certifie pas. Les indicateurs propres à l'organisme (résultats publiés, veille, compétences des intervenants, réclamations…) sont signalés « hors périmètre ».
- Avant l'audit : renseignez tarif, délai d'accès, lieu, contact et référent handicap (Paramètres → Informations Qualiopi), puis régénérez l'export.

---

## 7. Avant diffusion aux participants (obligatoire)

1. Lire l'encadré **Validation humaine nécessaire** de l'écran Qualité.
2. Faire relire le QCM par un second expert (bonnes réponses et distracteurs).
3. Vérifier les diapositives marquées « Donnée à vérifier ».
4. Ajuster les cas (entreprises et personnages fictifs) au contexte du client.
