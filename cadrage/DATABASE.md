# Mind Impact Studio : modèle de données initial

> Statut : **brouillon testé**. Les fichiers SQL sont dans `sql/`. Ils ont été appliqués sur un PostgreSQL 16 local avec un simulacre de Supabase et passent 8 tests d'isolation (`sql/test/run_tests.sh`). Ils n'ont **pas** encore été déployés sur un projet Supabase.

## 1. Règles appliquées

- Identifiants UUID, clés étrangères explicites.
- `organization_id` sur **toutes** les tables métier, y compris les tables enfants.
- **Clés étrangères composites** `(organization_id, id)` : une séquence de l'organisation A ne peut techniquement pas pointer vers un programme de l'organisation B (test T3).
- Montants : entiers (centimes ou micro-unités pour les coûts IA), jamais de nombre à virgule flottante.
- Dates : `timestamptz` ; affichage en Europe/Paris côté application.
- Statuts contrôlés par contraintes `CHECK`.
- RLS activée sur toutes les tables ; l'utilisateur non connecté n'a accès à rien.
- Tables immuables (versions de documents, versions de dossiers, journal d'audit) : ni modification ni suppression autorisées.
- Une table n'est créée qu'au lot qui l'utilise. Les tables P1/P2 ci-dessous sont **décrites, pas créées**.

## 2. Tables créées dans le brouillon (P0)

| Table | Rôle | Lot |
|---|---|---|
| organizations | Organisation (Mind Impact au départ) | L1 |
| profiles | Profil lié au compte Supabase, créé automatiquement | L1 |
| memberships | Appartenance + rôle : owner, admin, trainer, viewer | L1 |
| organization_settings | Fournisseur IA par défaut, plafonds mensuels et par génération | L1 |
| audit_logs | Journal des actions sensibles, écriture via fonction contrôlée | L1 |
| documents / document_versions | Bibliothèque, versions immuables avec empreinte SHA-256 | L2 |
| training_programs | Dossier de formation **et son brief** (champs typés) | L3 |
| training_objectives | Objectifs ordonnés, niveau de Bloom | L3 |
| training_sequences | Déroulé : séquences **et pauses**, minutage | L3 |
| sequence_objectives | Lien séquence ↔ objectifs (traçabilité) | L3 |
| learning_activities | Exercices, cas, consignes et corrigés formateur | L3 |
| assessments | Positionnement, formative, quiz, à chaud, à froid | L3 |
| slides | Plan de diapositives (source de l'export PPTX) | L3 |
| program_versions | Instantané complet du dossier, restaurable | L3 |
| jobs | Traitements longs (génération, export) et leurs statuts | L3/L4 |
| ai_generations | Journal IA : fournisseur, modèle, version de prompt, tokens, coût estimé | L3 |
| vue program_duration_check | Durée prévue vs somme du déroulé | L3 |

Stockage : bucket privé `documents`, chemin imposé `{organization_id}/{document_id}/…`, accès contrôlé par la même règle d'appartenance (test T1d, T2b).

## 3. Écarts volontaires avec le cahier des charges (à valider)

| Cahier des charges | Proposition | Raison |
|---|---|---|
| Brief non modélisé (training_programs ne porte que titre, secteur, public, niveau, durée) | Champs du brief ajoutés à `training_programs` (modalité, taille du groupe, prérequis, contraintes…) | Le brief est exigé en P0 (§2.2) |
| Aucune table pour les diapositives | Table `slides` | Supports P0 + export PPTX |
| « Historique / versions » sans table | Table `program_versions` (instantané) | Révision ciblée et retour arrière |
| `learning_activities`, `quote_lines`, `use_cases` sans organization_id | organization_id ajouté partout | Politiques RLS simples, rapides et vérifiables |
| `documents.related_type / related_id` (lien générique) | Clés étrangères explicites (`program_id`, puis `company_id`, `session_id` à leur lot) | Un lien générique n'est pas vérifié par la base |
| `ai_generations` + `ai_usage` séparés | Fusionnés | Relation 1-1, une table suffit |
| `prompt_templates` en base | Prompts versionnés dans le code | Relus, testés, historisés par Git |
| `ai_provider_settings.limits_json` | `organization_settings` avec colonnes typées | Plafonds vérifiables par contrainte |
| Table `jobs` absente | Ajoutée | Exigence §4.4 (statuts des traitements longs) |

## 4. Tables prévues aux lots suivants (non créées)

- **L5 CRM (P1)** : companies, contacts, leads, opportunities, interactions. Pipeline paramétrable : table `pipeline_stages` par organisation plutôt qu'une liste figée.
- **L5/L6 Missions (P1)** : training_sessions, participants (`data_retention_until` obligatoire), session_participants.
- **L6 Pilotage (P1)** : quotes, quote_lines (calculs serveur, montants en centimes), financial_entries (saisie, pas de comptabilité).
- **L7 Adoption (P2)** : adoption_projects, use_cases, action_items, metrics.
- **L8 Pré-SaaS** : invitations (jeton haché), quotas.

Conséquence assumée pour le Cockpit P0 : sans tables financières ni missions, il ne peut afficher en lot 1 à 4 que l'activité du Studio et de la Bibliothèque (voir DECISIONS.md, D5).

## 5. Contrôles testés automatiquement

| Test | Vérifie |
|---|---|
| T1 | Un utilisateur ne voit que les organisations, dossiers et fichiers de son organisation |
| T2 | Impossible de créer, modifier, supprimer ou déposer un fichier chez une autre organisation |
| T3 | Impossible de rattacher une donnée à un parent d'une autre organisation |
| T4 | Le rôle « viewer » lit mais n'écrit pas et ne lit pas le journal |
| T5 | Un visiteur non connecté n'accède à rien |
| T6 | Journal d'audit : acteur imposé par le serveur, pas d'écriture croisée ni directe |
| T7 | Calcul de la durée du déroulé |
| T8 | Création automatique du profil |

Contre-épreuve réalisée : en ouvrant volontairement une faille (lecture de tous les programmes), le test T1b échoue comme attendu.
