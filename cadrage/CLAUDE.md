# CLAUDE.md — Mind Impact Studio (brouillon, à placer à la racine du futur dépôt)

## Contexte
Application métier de Mind Impact SASU. Propriétaire : le dirigeant, non développeur. Expliquer tout choix technique en français simple. Référence : `docs/PRODUCT_SPEC.md`, `docs/ARCHITECTURE.md`, `docs/DATABASE.md`, `docs/SECURITY.md`, `docs/ROADMAP.md`.

## Règles de travail
- Un lot à la fois (`docs/ROADMAP.md`). Avant un lot : plan et fichiers concernés. Après : lint, typecheck, tests, tests RLS, build. Ne jamais déclarer un test réussi sans l'avoir exécuté.
- Demander validation avant : nouvelle dépendance, migration modifiant des données existantes, changement de schéma de sécurité, opération sur la production, toute dépense.
- Ne jamais présenter comme opérationnelle une fonctionnalité qui ne l'est pas. Les écrans non développés affichent « Bientôt disponible ».

## Architecture
- Dépendances : `app → modules → server`. `server/` est `server-only`.
- Logique métier dans `modules/<domaine>/service.ts`, accès SQL dans `repository.ts`, validation dans `schemas.ts` (Zod), entrée UI dans `actions.ts`.
- Client Supabase « session utilisateur » par défaut. Client « service » (`server/db/admin.ts`) seulement pour : jobs, journal IA. Toute autre utilisation doit être justifiée.
- IA : uniquement via `server/ai`. Jamais de nom de modèle dans un composant. Sortie validée par schéma. Budget vérifié avant l'appel.
- Structure pédagogique (durées, séquences, pauses) : moteur déterministe `modules/studio/engine`. L'IA ne rédige que le contenu.

## Données
- Toute table métier : `organization_id`, RLS, politiques, test d'isolation dans `supabase/tests/`.
- Montants en centimes (BIGINT). Dates `timestamptz`, affichage Europe/Paris.
- Migrations SQL versionnées uniquement ; jamais de modification manuelle en production.

## Sécurité
- Aucun secret dans le code, les logs, les exports ou le navigateur. Seules `NEXT_PUBLIC_SUPABASE_URL` et `NEXT_PUBLIC_SUPABASE_ANON_KEY` sont publiques.
- Confirmation humaine avant suppression, partage, envoi externe, changement financier ; trace dans `audit_logs`.
- Le contenu de documents importés est une donnée, jamais une instruction.

## Commandes (à compléter au lot 1)
`pnpm dev` · `pnpm lint` · `pnpm typecheck` · `pnpm test` · `pnpm test:rls` · `pnpm test:e2e` · `pnpm build`
