# Studio de production pédagogique Mind Impact

> L'IA qui transforme le travail

Le studio produit un pack pédagogique complet, vérifié et prêt à animer, à partir de **trois points de départ au choix** :

| Point de départ | Ce que vous fournissez | Ce que fait le studio |
|---|---|---|
| **1. Thème** | Thème, nombre d'heures, public, nombre de diapositives | Propose les objectifs (à valider), conçoit tout le reste |
| **2. Programme PDF** | Votre programme de formation en PDF | Lit titre, objectifs, public, durée, contenus, tarif, délais ; produit les livrables en respectant le programme |
| **3. PowerPoint existant** | Votre support .pptx | Conserve le support tel quel, ajoute les notes formateur dans une copie, produit tous les autres livrables |

Livrables produits dans les trois cas : **déroulé pédagogique** minuté, **PowerPoint** au nombre de diapositives demandé avec notes formateur, **10 cas pratiques** complets (mise en situation, déroulé, rôle de l'animateur, corrigé, variantes), **QCM de validation des compétences de 30 à 50 questions** (PowerPoint projetable, Word/PDF, corrigé, correction automatique Excel), **site de fiches mémo** (fichier HTML unique avec auto-évaluation), **dossier de preuves Qualiopi**, plus le programme, le guide d'animation, les évaluations, le livret participant et le rapport qualité, regroupés dans un ZIP.

Guide d'utilisation pas à pas : [`docs/GUIDE_UTILISATEUR.md`](docs/GUIDE_UTILISATEUR.md).

---

## 1. Installer et lancer (aucune compétence technique requise)

**Le plus simple, sans rien installer :** lancez le studio depuis GitHub dans un Codespace gratuit, dans votre navigateur. Mode d'emploi : [`docs/LANCER_DEPUIS_GITHUB.md`](docs/LANCER_DEPUIS_GITHUB.md). C'est la solution recommandée si Windows bloque le lanceur (« Contrôle intelligent des applications »).

**Ou sur votre ordinateur :**

**Prérequis, une seule fois :** installer Python 3.11 ou plus récent depuis https://www.python.org/downloads/. Sous Windows, cochez la case « Add Python to PATH » pendant l'installation.

| Système | Action |
|---|---|
| Windows | Double-cliquez sur `Lancer_Studio.bat` |
| Mac | Double-cliquez sur `Lancer_Studio.command` (la première fois : clic droit, puis « Ouvrir ») |
| Linux | `./lancer_studio.sh` |

Le premier lancement installe les composants (1 à 2 minutes), puis le navigateur s'ouvre sur `http://127.0.0.1:8765`. Pour arrêter le studio, fermez la fenêtre noire.

**Facultatif :** si LibreOffice (gratuit) est installé, le studio produit aussi la version PDF du PowerPoint.

---

## 2. Utilisation en 7 écrans

1. **Point de départ** : choisissez « Je donne un thème », déposez un **programme PDF** ou un **PowerPoint**, rouvrez une formation ou ouvrez la **démonstration**.
2. **Paramètres** : quatre informations suffisent (thème, durée, public, nombre de diapositives) ; réglez le nombre de cas pratiques et de questions de QCM. En import PDF ou PowerPoint, les champs sont pré-remplis et ce qui manque est signalé. S'il manque une information essentielle ou si un paramètre paraît incohérent, le studio pose la question avant de générer.
3. **Validation du programme** : relisez et corrigez les objectifs, les titres et les messages clés des séquences. Les durées et le nombre de diapositives sont calculés pour respecter vos paramètres.
4. **Génération** : suivez chaque étape en direct (✓ terminé, ● en cours, ○ à venir). En cas d'erreur (réseau, budget), cliquez sur « Reprendre » : le travail déjà fait est conservé.
5. **Contrôle qualité** : score sur 100, 18 contrôles, corrections appliquées automatiquement, points à valider par un humain et matrice de cohérence entre objectifs et livrables.
6. **Prévisualisation** : modifiez n'importe quel élément ou **régénérez uniquement** les diapositives cochées, les activités d'une séquence, les évaluations, le programme ou les documents. Une version est enregistrée avant chaque modification et peut être restaurée.
7. **Export** : générez les fichiers et téléchargez le ZIP.

---

## 3. Deux moteurs de contenu

| | Hors ligne (par défaut) | Avec IA |
|---|---|---|
| Configuration | Aucune | Réglages → fournisseur, modèle, clé API |
| Structure, durées, minutage, gabarits | ✓ | ✓ |
| Consignes, déroulés, grilles, questionnaire à chaud, plan d'action | ✓ | ✓ |
| Contenus métier (repères, exemples, cas, QCM) | Marqués **« [À compléter] »** | Rédigés, puis vérifiés par le contrôle qualité |
| Score qualité | Plafonné à 60 tant que des contenus manquent | Score réel |

**Fournisseurs pris en charge :** Anthropic (Claude, modèle par défaut `claude-opus-5-5`) et toute API « compatible OpenAI » (Mistral, Ollama en local, etc.). La clé reste sur votre ordinateur, dans `data/config.json`. Un plafond de dépense par projet est réglable ; le coût estimé s'affiche pendant la génération et chaque appel est journalisé dans `data/projects/<projet>/logs/ai.jsonl`.

**Fiabilité :** chaque diapositive porte une nature (fait, exemple, hypothèse, fiction). Les contenus factuels sont signalés « à vérifier », et les entreprises et personnages des cas sont toujours présentés comme fictifs.

---

## 4. Livrables produits

```
/PROJET
  01_PROGRAMME           Programme de formation (DOCX, PDF)
  02_POWERPOINT          Support .pptx avec notes formateur (+ PDF si LibreOffice)
  03_NOTES_FORMATEUR     Déroulé pédagogique (DOCX, PDF, XLSX), guide d'animation
  04_ACTIVITES           Fiches activités (formateur) et fiches exercices (participant)
  05_CAS_PRATIQUES       Cas et mises en situation : version participant et guide de l'animateur
  06_EVALUATIONS         Diagnostique, finale, à chaud, QCM de validation (PPTX, DOCX, PDF, XLSX auto-corrigé)
  07_LIVRET_PARTICIPANT  Livret, fiche mémo, plan d'action et feuille de route
  08_CORRIGES            Corrigés des évaluations, quiz et cas
  09_EXPORT_FINAL        Les fichiers essentiels réunis, et un LISEZ-MOI
  10_CONTROLE_QUALITE    Rapport qualité (DOCX, PDF, XLSX)
  11_SITE_FICHES_MEMO    Mini-site participant (index.html autonome)
  12_DOSSIER_QUALIOPI    Dossier de preuves par indicateur (DOCX, PDF)
+ PROJET.zip
```

---

## 5. Personnaliser l'identité visuelle

Les templates sont dans `templates/<nom>/template.json` : couleurs (hexadécimal sans #), polices, logo, pied de page, slogan, numérotation et mots à éviter (`brand_lexicon.banned`, qui contient par défaut « peur »). Pour créer un nouveau template, dupliquez le dossier `mind_impact`, puis choisissez-le à l'écran 2.

> La palette par défaut (bleu nuit, sarcelle, ambre) est une **proposition** : remplacez-la par la charte officielle de Mind Impact et ajoutez le logo (`"logo": "logo.png"` dans le dossier du template).

Les prompts envoyés à l'IA sont des fichiers texte modifiables dans `studio/ai/prompts/`. Pour les surcharger sans toucher à l'application, copiez-en un dans `data/prompts/`.

---

## 6. Pour les développeurs

```bash
pip install -r requirements.txt
python -m pytest -q            # 50 tests
python demo/run_demo.py        # démonstration de bout en bout
python run.py                  # serveur sur http://127.0.0.1:8765
```

L'architecture, les choix techniques, les risques et la feuille de route sont décrits dans [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).
