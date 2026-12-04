# Mind Impact Studio : spécification produit (synthèse opérationnelle)

> Source : « Cahier des charges Mind Impact Studio V1 » du 04/12/2026. Ce document ne le remplace pas : il le traduit en périmètre développable et signale les écarts.

## 1. Promesse

Le poste de travail numérique de Mind Impact : préparer une formation en moins de temps, avec des livrables cohérents et contrôlables, puis (P1) suivre clients et missions, puis (P2) piloter l'adoption de l'IA chez les clients.

Mesure du succès : temps gagné par dossier, qualité des livrables, coût IA par dossier, usage hebdomadaire. Pas le nombre de modules.

## 2. Utilisateurs

- **V1** : un utilisateur, le dirigeant (rôle owner).
- **Ensuite** : collaborateurs et formateurs (trainer), entreprises clientes en lecture (viewer). Le schéma de données les prévoit dès maintenant ; les écrans d'invitation viennent en L8.

## 3. Périmètre P0 (V1 privée)

| Module | Inclus en V1 | Exclu de V1 |
|---|---|---|
| Connexion / Administration | Connexion, MFA, profil, organisation, consommation IA, journal | Invitations, gestion multi-utilisateurs |
| Cockpit | Actions et activité du Studio et de la Bibliothèque | Indicateurs financiers (arrivent avec Pilotage, voir D5) |
| Bibliothèque | Catégories, upload, versions, recherche, prévisualisation simple, lien vers un dossier | Partage client effectif (le statut existe, l'accès client vient en L8) |
| Studio | Brief, programme, déroulé minuté avec pauses, activités et corrigés, évaluations, plan de diapositives, révision ciblée, historique | Assistant conversationnel libre |
| Exports | DOCX, XLSX, PPTX, PDF natif | Conversion PPTX → PDF |

## 4. Parcours de référence (critère d'acceptation du Studio)

1. Créer un dossier, saisir le brief (ou partir d'un modèle).
2. Générer le programme → relire, corriger les objectifs.
3. Générer le déroulé → durée totale contrôlée automatiquement, pauses visibles.
4. Générer activités, cas, consignes et corrigés.
5. Générer évaluations et quiz.
6. Générer le plan de diapositives.
7. Exporter DOCX / PPTX / PDF / XLSX.
8. Relire, valider : le dossier passe en « validé » et une version est figée.

À chaque étape : modification manuelle possible, régénération d'une seule partie, version précédente restaurable. Tout contenu généré est une **proposition** à valider.

## 5. Règles métier non négociables

- Somme des séquences + pauses = durée du brief (calcul déterministe, pas l'IA).
- Chaque séquence rattachée à au moins un objectif ; chaque objectif évalué.
- Cas pratiques présentés comme fictifs ; contenus factuels signalés « à vérifier ».
- Lexique de marque appliqué aux contenus générés (le mot « peur » est exclu, comme dans l'app actuelle).
- Aucun prix, calcul financier ou avis de conformité produit par l'IA.

## 6. Hors périmètre MVP

Repris du cahier des charges §8 : application mobile native, comptabilité et facturation réglementaire, signature électronique, agents autonomes, marketplace, paiement SaaS, intégrations ERP/CRM, portail client complet.
