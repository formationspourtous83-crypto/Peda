# Mind Impact Studio : feuille de route

> Un lot à la fois. Pas de lot suivant tant qu'un critère bloquant du lot en cours échoue. Démonstration et validation par le dirigeant à la fin de chaque lot.

| Lot | Contenu | Priorité | Critère d'acceptation | Statut |
|---|---|---|---|---|
| L0 Cadrage | Audit, architecture, modèle de données, décisions | — | Décisions D1 à D8 arbitrées | **En attente de validation** |
| L1 Fondation | Projet Next.js, connexion + MFA, organisation, rôles, RLS, navigation, design system, CI | P0 | Connexion sécurisée ; tests RLS verts ; build réussi ; aucun secret dans le code envoyé au navigateur | À faire |
| L2 Bibliothèque | Téléversement contrôlé, stockage privé, versions, recherche, catégories | P0 | Upload/téléchargement autorisés ; aucun accès croisé | À faire |
| L3 Studio | Brief, moteur de durées, programme, déroulé, activités, évaluations, diapositives, versions, révision ciblée, couche IA | P0 | Dossier cohérent ; durée contrôlée ; édition possible ; coût par dossier mesuré | À faire |
| L4 Exports | DOCX, XLSX, PPTX, PDF | P0 | Fichiers ouvrables et éditables ; rendu vérifié | À faire |
| — Jalon | **Utilisation réelle pendant 2 à 4 semaines** sur de vraies formations, mesure du temps gagné | — | Gain mesuré vs période de référence | — |
| L5 CRM | Entreprises, contacts, prospects, pipeline, interactions, propositions | P1 | Cycle prospect testé de bout en bout | Après jalon |
| L6 Missions & Pilotage | Sessions, participants, devis, recettes/dépenses, indicateurs | P1 | Calculs testés, formules documentées | Après L5 |
| L7 Adoption IA | Projets, cas d'usage, plans d'action, mesures | P2 | Un projet client suivi de bout en bout | — |
| L8 Pré-SaaS | Invitations, onboarding, quotas, audit de sécurité externe | P2 | Audit sécurité et tests multi-organisation | — |

## Lot 1 — Fondation : étapes détaillées

| # | Étape | Livrable vérifiable |
|---|---|---|
| 1.1 | Création du dépôt, Next.js + TypeScript strict, ESLint, Prettier, versions figées | `pnpm build` passe |
| 1.2 | Intégration continue GitHub Actions : lint, types, tests unitaires, tests RLS, build | Badge vert sur chaque push |
| 1.3 | Variables d'environnement validées au démarrage (`server/env.ts`), `.env.example`, séparation clés publiques / secrètes | L'app refuse de démarrer si une variable manque |
| 1.4 | Migration 0001 (identité, rôles, paramètres, audit) + tests RLS en CI | Tests T1, T4, T5, T6, T8 verts |
| 1.5 | Projet Supabase dev : application de la migration, création de l'organisation Mind Impact et de votre compte owner | Connexion réelle possible |
| 1.6 | Connexion, déconnexion, MFA TOTP, protection de toutes les pages `(app)` | Une page protégée redirige vers la connexion |
| 1.7 | Couche serveur : `requireRole`, erreurs compréhensibles, journal d'audit | Tests unitaires des permissions |
| 1.8 | Design system (couleurs, typographie, composants), navigation latérale + mobile ; pages des modules futurs marquées « Bientôt disponible » (aucune fausse fonctionnalité) | Revue visuelle avec vous |
| 1.9 | Administration minimale : profil, organisation, journal d'audit en lecture | Consultable par le rôle owner |
| 1.10 | Tests de bout en bout : connexion, accès refusé sans session, isolation entre deux organisations de test | Playwright vert |
| 1.11 | Contrôle anti-fuite : recherche automatique de clés dans le code envoyé au navigateur | Aucun motif de clé trouvé |
| 1.12 | Déploiement de prévisualisation Vercel (si D3 tranchée) + documentation à jour | URL de démonstration privée |

Hors lot 1 : bibliothèque, Studio, IA, exports.

Prérequis de votre part pour démarrer L1 : décisions D1, D2, D3 (au minimum le projet Supabase dev) et D8.
