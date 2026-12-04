# Mettre le studio en ligne sur Hostinger

Résultat : le studio est accessible depuis n'importe quel appareil (PC, téléphone Android, tablette) à une adresse du type `https://studio.votredomaine.fr`, protégée par un identifiant et un mot de passe.

## 0. Ce qu'il faut

| Élément | Pourquoi |
|---|---|
| **Un VPS Hostinger** (un plan « KVM ») | L'hébergement web mutualisé, même « illimité », ne fait pas tourner d'application Python : Hostinger réserve Python aux VPS |
| **Un nom de domaine** (celui de votre offre actuelle convient) | Pour l'adresse et le cadenas HTTPS |
| **Votre clé d'IA** (Anthropic) | Pour la rédaction des contenus |
| **Un accès en lecture au dépôt GitHub** | Pour copier le studio sur le serveur |

Le plus petit VPS suffit pour un seul utilisateur. Prenez le palier au-dessus si la conversion des PowerPoint en PDF s'avère lente.

## 1. Créer le VPS
1. hPanel → **VPS** → acheter le plan.
2. À la configuration, choisissez le système **Ubuntu 24.04 avec Docker** (modèle « Applications »). S'il n'est pas proposé, prenez **Ubuntu 24.04** : Docker s'installe à l'étape 4.
3. Définissez le mot de passe « root » du serveur et notez l'**adresse IP** du VPS.

## 2. Faire pointer le sous-domaine vers le VPS
1. hPanel → **Domaines** → votre domaine → **DNS / Serveurs de noms**.
2. Ajoutez un enregistrement **A** : nom `studio`, valeur = adresse IP du VPS, TTL par défaut.
3. Attendez 5 à 30 minutes que la modification se propage.

## 3. Créer un accès GitHub en lecture (le dépôt est privé)
1. GitHub → photo de profil → **Settings** → **Developer settings** → **Personal access tokens** → **Fine-grained tokens** → **Generate new token**.
2. Repository access : **Only select repositories** → `peda`. Permissions : **Contents : Read-only**. Durée : 90 jours.
3. Copiez le jeton (il ne s'affiche qu'une fois).

## 4. Installer le studio sur le serveur
hPanel → VPS → **Terminal du navigateur** (ou toute connexion SSH). Copiez-collez les lignes une par une :

```bash
# seulement si Docker n'est pas déjà installé (étape 1, point 2)
curl -fsSL https://get.docker.com | sh

# récupérer le studio (identifiant : votre nom GitHub ; mot de passe : le jeton de l'étape 3)
git clone -b ccr-eb585e1a-2gy961 https://github.com/formationspourtous83-crypto/peda.git studio
cd studio

# créer le fichier de configuration
cp .env.example .env
nano .env
```

Dans l'éditeur `nano`, remplacez les quatre valeurs suivantes :
- `DOMAIN` : votre sous-domaine, par exemple `studio.votredomaine.fr` ;
- `STUDIO_USER` et `STUDIO_PASSWORD` : vos identifiants, avec 12 caractères minimum pour le mot de passe ;
- `ANTHROPIC_API_KEY` : votre clé d'IA.

Enregistrez avec **Ctrl + O**, puis Entrée, et quittez avec **Ctrl + X**.

Lancez ensuite le studio (la première fois, comptez 5 à 10 minutes) :

```bash
docker compose up -d --build
```

## 5. Utiliser le studio
Ouvrez `https://studio.votredomaine.fr` sur n'importe quel appareil, puis saisissez l'identifiant et le mot de passe. Sur Android, ajoutez la page à l'écran d'accueil (menu du navigateur → **Ajouter à l'écran d'accueil**).

## Entretien

| Besoin | Commande dans le terminal du VPS |
|---|---|
| Mettre à jour le studio | `cd studio && git pull && docker compose up -d --build` |
| Voir les messages en cas de problème | `cd studio && docker compose logs --tail 100 studio` |
| Redémarrer | `cd studio && docker compose restart` |
| Changer le mot de passe | `nano .env`, puis `docker compose up -d` |

**Sauvegardes :** les projets sont stockés dans un volume Docker sur le VPS. Activez les **sauvegardes ou instantanés** du VPS dans hPanel, et téléchargez régulièrement les ZIP de vos formations importantes.

## Sécurité
- Le mot de passe protège toutes les pages et tous les fichiers. Les tentatives erronées sont ralenties.
- La clé d'IA reste sur le serveur : elle n'apparaît jamais dans le navigateur.
- Le fichier `.env` n'est jamais envoyé sur GitHub.
- Fixez un plafond de dépense dans **⚙ Réglages** et dans votre console Anthropic.
