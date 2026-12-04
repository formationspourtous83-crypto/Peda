# Lancer le studio depuis GitHub (gratuit, sans rien installer)

Le studio tourne dans un **Codespace** : un ordinateur temporaire fourni par GitHub, utilisé depuis votre navigateur.
Rien ne s'installe sur votre PC : le Contrôle intelligent des applications de Windows n'intervient donc pas.

## Gratuit, sans risque de facturation
- Un compte GitHub gratuit inclut 120 « heures-cœur » par mois, soit environ **60 heures d'utilisation** sur la machine à 2 cœurs utilisée ici, et 15 Go de stockage.
- **N'enregistrez aucun moyen de paiement** dans GitHub : une fois le quota atteint, GitHub bloque simplement l'accès jusqu'au mois suivant, sans rien facturer. Vous êtes prévenu par courriel à 75 %, 90 % et 100 %.
- Arrêtez le Codespace après chaque séance (voir plus bas) : un Codespace arrêté ne consomme plus d'heures.

## Première fois (5 minutes)
1. Ouvrez le dépôt `peda` sur github.com et sélectionnez la branche **ccr-eb585e1a-2gy961**.
2. Bouton vert **Code** → onglet **Codespaces** → **Create codespace on ccr-eb585e1a-2gy961**.
3. Patientez 3 à 5 minutes : un éditeur s'ouvre dans le navigateur et installe les composants.
4. Le studio s'ouvre dans un nouvel onglet. S'il ne s'ouvre pas : en bas de l'éditeur, onglet **PORTS**, ligne « Studio pédagogique », cliquez sur l'icône du globe.

## Les fois suivantes (1 minute)
github.com → **Code** → **Codespaces** → cliquez sur votre Codespace existant. Vos formations sont conservées.

## Arrêter après chaque séance
github.com/codespaces → les trois points à droite du Codespace → **Stop codespace**.
(GitHub l'arrête aussi automatiquement après 30 minutes d'inactivité.)

## Récupérer vos fichiers
Dans le studio : écran **Export** → **Télécharger le ZIP**. Le fichier arrive dans les Téléchargements de votre PC.

## Si le studio ne s'ouvre pas
Dans l'éditeur, menu ☰ → **Terminal** → **New Terminal**, puis tapez :
```
python run.py --no-browser
```
et ouvrez le port 8765 depuis l'onglet **PORTS**.

## Confidentialité
L'adresse du studio est privée : elle n'est accessible qu'une fois connecté à votre compte GitHub. Ne changez pas la visibilité du port en « Public ».
