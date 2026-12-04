# Décisions à arbitrer par le dirigeant

> Chaque décision : options, recommandation, conséquence si vous ne tranchez pas. Une fois arbitrée, elle devient un fichier `docs/decisions/ADR-xxx.md` dans le dépôt.

## D1. Que faire de l'application Python existante (dépôt Peda) ? — BLOQUANT

Constat : le dépôt contient un studio pédagogique local fonctionnel (Python, ≈ 5 000 lignes, 39 tests dont 37 passent ; les 2 échecs viennent d'une mise à jour non maîtrisée d'une bibliothèque, pas d'un défaut de l'application). Il couvre déjà une grande partie du Studio P0 : moteur de durées, contrôle qualité, exports PPTX/DOCX/XLSX/PDF, IA. Il n'a ni comptes utilisateurs, ni base de données, ni hébergement en ligne.

| Option | Bénéfices | Risques | Effort |
|---|---|---|---|
| **A. Réécriture TypeScript progressive**, l'app Python servant de référence et restant utilisable en local d'ici là | Une seule technologie, conforme au cahier des charges, déployable sur Vercel, plus simple à maintenir pour vous | Refaire un travail existant ; quelques semaines avant d'égaler la richesse actuelle des exports | Élevé mais étalé sur L3-L4 |
| B. Hybride : Next.js pour la plateforme + service Python pour la génération | Réutilise l'existant tout de suite | Deux langages, deux hébergements (Vercel ne fait pas tourner LibreOffice), deux fois plus de pannes possibles et de mises à jour | Moyen au départ, élevé à l'usage |
| C. Garder Python seul et lui ajouter base et comptes | Continuité | Écart complet avec le cahier des charges ; moins adapté à un produit en ligne multi-clients | Moyen |

**Recommandation : A.** Pour un produit à commercialiser et maintenu par quelqu'un qui n'est pas développeur, une seule technologie vaut plus que la réutilisation immédiate. Le moteur pédagogique (règles de durée, méthodes, contrôle qualité) sera porté en priorité, en reprenant les mêmes cas de test.
En complément : corriger dès maintenant les 2 tests de l'app Python en figeant ses versions (≈ 15 min) pour que vous puissiez continuer à l'utiliser.

## D2. Où héberger le code ? — BLOQUANT

| Option | Avis |
|---|---|
| **A. Nouveau dépôt privé `mind-impact-studio`** | Recommandé : historique propre, nom explicite, l'app Python reste intacte dans Peda |
| B. Dans Peda (sous-dossier) | Mélange deux applications et deux technologies |
| C. Dans `mind-impact-veille-formateur` (vide) | Nom trompeur, à réserver à son projet |

Je peux créer le dépôt privé sur votre compte GitHub si vous me le demandez explicitement.

## D3. Comptes, région et budget d'hébergement — BLOQUANT pour le lot 1

Je ne peux pas créer de comptes à votre place ni souscrire. Proposition :
- **Maintenant** : un projet Supabase **gratuit** nommé `mind-impact-studio-dev`, région **Paris (eu-west-3) si proposée**, uniquement avec des données fictives.
- **Avant la première donnée réelle** : Supabase Pro (sauvegardes quotidiennes) + Vercel Pro. Repère du cahier des charges : environ 45 USD/mois hors taxes et hors IA — à revalider sur les pages de tarifs au moment de souscrire.
- À vérifier dans les conditions Vercel : le plan gratuit (Hobby) est, à ma connaissance, réservé à un usage non commercial ; un outil interne d'entreprise relèverait donc du plan Pro. Je n'ai pas pu consulter la page (réseau bloqué dans cette session).

Vous aurez à me transmettre les clés **par le formulaire sécurisé de la session**, jamais dans le chat.

## D4. IA : fournisseur par défaut et plafonds de dépense

Proposition : Claude par défaut, OpenAI en second fournisseur configuré mais désactivé tant qu'un besoin n'est pas avéré. Plafonds **à fixer par vous** (je ne propose pas de montant sans mesure réelle) ; l'IA reste désactivée tant qu'aucun plafond n'est saisi. Premier objectif du lot 3 : mesurer le coût réel d'un dossier type pour fixer ces plafonds sur des données.

Question corollaire : avez-vous déjà des comptes API Anthropic et OpenAI au nom de Mind Impact, avec conditions de non-utilisation des données pour l'entraînement ?

## D5. Périmètre réel du Cockpit P0 (incohérence du cahier des charges)

Le Cockpit est P0 mais ses indicateurs (CA, devis, missions, rentabilité) dépendent de tables P1 (pilotage, missions). Et l'annexe du cahier des charges ne cite pas le Cockpit dans la V1.

**Recommandation** : Cockpit P0 = page d'accueil orientée actions sur ce qui existe (dossiers en cours, dernières générations, documents récents, consommation IA du mois, données manquantes). Les indicateurs financiers arrivent avec le lot Pilotage, avec date de mise à jour et alerte de données manquantes. Aucun chiffre affiché sans source.

## D6. Conservation des contenus et journaux

Propositions à valider (ou à faire valider par votre conseil RGPD) :
- Résultat IA brut (`output_json`) : supprimé **30 jours** après génération ; le contenu validé vit dans les tables du dossier.
- Entrées envoyées à l'IA : jamais stockées, seulement une empreinte.
- Journal d'audit : **12 mois**.
- Documents et dossiers : conservés jusqu'à suppression par vous.
- Données stagiaires (P1) : durée à définir avec le responsable qualité avant le lot Missions.

## D7. Identité visuelle

Le cahier des charges indique « bleu profond, or en accent ». L'app Python utilise une palette provisoire (bleu nuit, sarcelle, ambre). Merci de fournir : codes couleur officiels, logo (SVG ou PNG haute définition), police éventuelle. À défaut, je propose une palette provisoire clairement marquée comme telle.

## D8. Connexion au Studio

Proposition par défaut (sauf avis contraire) : e-mail + mot de passe, **double authentification (application TOTP) obligatoire pour le rôle owner**, inscription publique **désactivée** (votre compte est créé manuellement). Lien magique par e-mail écarté en V1 : il impose un service d'e-mail transactionnel.
