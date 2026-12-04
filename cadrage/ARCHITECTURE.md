# Mind Impact Studio : architecture (proposition à valider)

> Statut : **cadrage (lot 0)**. Rien n'est implémenté côté Next.js à ce stade. Ce document décrit la cible et les choix ; il sera mis à jour à chaque lot.

## 1. Principe directeur

Un **monolithe modulaire** : une seule application Next.js, une seule base PostgreSQL (Supabase), découpée en **modules métier** indépendants (Bibliothèque, Studio, CRM…). Pas de microservices, pas d'agents autonomes, pas de file de messages en V1.

Pour un dirigeant : une seule application à déployer, un seul endroit où chercher une erreur, un seul coût d'hébergement. Les modules sont rangés de façon à pouvoir être extraits plus tard si un jour le volume le justifie.

## 2. Vue d'ensemble

```
Navigateur (pages React, aucune clé secrète)
        │  formulaires → Server Actions   |   téléchargements, exports → Route Handlers
        ▼
┌──────────────────── Serveur Next.js (Vercel, région Paris à confirmer) ────────────────────┐
│  app/          pages et points d'entrée (minces : vérifient la session puis délèguent)     │
│  modules/      logique métier par domaine : identity, library, studio, exports, …          │
│                 └─ chaque module : schemas (Zod) → service (règles) → repository (SQL)      │
│  server/       briques transverses : auth/permissions, ai/, storage/, jobs/, audit/, env   │
└───────────────┬───────────────────────────────┬──────────────────────────────┬─────────────┘
                ▼                               ▼                              ▼
   Supabase PostgreSQL (RLS)        Supabase Storage (bucket privé)     API Claude / OpenAI
   + Supabase Auth (MFA)            URLs signées courtes                (via adaptateurs)
```

### Double barrière de sécurité
1. **Serveur** : chaque action vérifie la session et le rôle (`requireRole`) avant d'agir.
2. **Base** : la Row Level Security refuse toute ligne d'une autre organisation, même si le code serveur contient un bug. Testé (voir `sql/test/`).

Le serveur utilise par défaut **la session de l'utilisateur** (donc soumise à la RLS). La clé « service » de Supabase, qui contourne la RLS, est réservée à quelques opérations listées (journal IA, jobs) et isolée dans un fichier unique `server/db/admin.ts` marqué `server-only`.

## 3. Choix techniques et justification

| Couche | Choix | Version relevée le 04/12/2026 | Pourquoi |
|---|---|---|---|
| Application | Next.js App Router + TypeScript strict | next 16.5, TS 7.0 | Exigé par le cahier des charges ; front et serveur au même endroit |
| Interface | Tailwind CSS + composants shadcn/ui (copiés dans le dépôt) | tailwind 4.3 | Accessibles, personnalisables, pas de dépendance à un éditeur |
| Formulaires | React Hook Form + Zod | rhf 7.92, zod 4.6 | Même schéma de validation côté navigateur et serveur |
| Données / Auth / Fichiers | Supabase (PostgreSQL, Auth, Storage) | supabase-js 2.120, @supabase/ssr 0.12 | RLS native, MFA, sauvegardes en plan Pro |
| IA | SDK officiels Anthropic et OpenAI derrière une interface interne | @anthropic-ai/sdk 1.17, openai 7.69 | Changer de fournisseur sans toucher au reste |
| DOCX | `docx` | 9.16 | Styles, en-têtes, tableaux natifs Word |
| XLSX | `exceljs` | 4.4 | Formules et formats ; **risque** : maintenance lente (voir §7) |
| PPTX | `pptxgenjs` | 4.0 | Masques, mises en page, notes formateur |
| PDF | `pdfmake` (génération native, pas de conversion) | 0.3 | Fonctionne sur Vercel sans navigateur ni LibreOffice |
| Tests | Vitest (unitaires) + Playwright (parcours) + tests SQL RLS | vitest 5.1, playwright 1.65 | Couvrent règles, droits et parcours |
| Hébergement | Vercel + Supabase, région UE | — | Exigé ; régions à vérifier à la création |

Les versions seront figées dans `package.json` (pas de `^` sur les bibliothèques critiques). L'application Python existante échoue aujourd'hui à 2 tests précisément parce que ses dépendances ne sont pas figées.

## 4. Couche IA

```
server/ai/
├── provider.ts          interface AIProvider : generateStructured(schema), usage, erreurs normalisées
├── adapters/
│   ├── anthropic.ts     API Messages
│   └── openai.ts        API Responses
├── model-registry.ts    alias métier → modèle réel (ex. "redaction-standard" → modèle Claude choisi)
├── prompts/             prompts versionnés DANS LE CODE (studio.programme/v1.ts…), testés
├── usage-meter.ts       tokens, durée, coût estimé → table ai_generations
├── budget.ts            plafond par génération et par mois, vérifié AVANT l'appel
└── policy.ts            ce qui peut être envoyé (taille, données personnelles retirées)
```

Règles :
- Les composants d'interface ne connaissent que des alias (« rédaction standard », « rédaction rapide »), jamais un nom de modèle.
- Chaque sortie IA est validée par un schéma Zod. Sortie invalide = une relance automatique, puis échec explicite (statut `invalid_output`), jamais de données partielles silencieuses.
- **La structure n'est pas confiée à l'IA** : les durées, le nombre de séquences et les pauses sont calculés par un moteur déterministe (repris de l'application Python existante). L'IA rédige le contenu dans ce cadre. C'est ce qui garantit « somme des séquences = durée totale ».
- Prompts dans le code plutôt qu'en base (écart assumé avec la table `prompt_templates` du cahier des charges) : ils sont versionnés par Git, relus et testés. La base enregistre seulement `prompt_key` + `prompt_version` utilisés. Une édition en base pourra venir en P2 si le besoin est réel.

## 5. Traitements longs

Constat : une génération complète (programme + déroulé + activités + évaluations + diapositives) enchaîne plusieurs appels IA et peut dépasser la durée maximale d'une requête sur Vercel.

Réponse V1, simple :
- **Génération par étape**, dans l'ordre du parcours §3.1 du cahier des charges (programme, puis déroulé, puis activités…). Chaque étape = un appel court, validé par l'utilisateur avant la suivante. Cela respecte aussi la validation humaine.
- Table `jobs` (statuts `queued / processing / completed / failed`) pour les exports et les étapes longues ; l'interface interroge le statut. Reprise manuelle d'une étape échouée.
- File de tâches dédiée seulement si les volumes le justifient (P2 ou plus tard).

## 6. Génération documentaire

Une source unique : le dossier de formation en base. Chaque format est un « rendu » de ces données :

```
modules/exports/
├── brand/theme.ts       couleurs, polices, logo, mentions (charte Mind Impact)
├── docx/programme.ts    programme de formation
├── docx/livret.ts       livret participant, fiches activités, corrigés
├── xlsx/deroule.ts      déroulé minuté, grilles d'évaluation (formules)
├── pptx/support.ts      support à partir de la table slides, notes formateur
└── pdf/programme.ts     PDF natif du programme
```

Fichiers générés côté serveur → bucket privé `documents` → enregistrés comme `document_versions` → téléchargés par URL signée valable quelques minutes.

Contrôle qualité des exports (lot 4) : chaque fichier est rouvert automatiquement dans les tests (et converti par LibreOffice en environnement de test pour vérifier qu'il s'ouvre sans erreur).

## 7. Risques techniques identifiés

| Risque | Gravité | Réponse |
|---|---|---|
| Réécrire en TypeScript ce que l'app Python fait déjà (≈ 5 000 lignes) | Élevée (délai) | Porter **progressivement** en s'appuyant sur l'app Python comme référence fonctionnelle et sur ses tests comme cas de contrôle (voir DECISIONS.md, D1) |
| Durée max des fonctions Vercel | Moyenne | Génération par étape + jobs (§5) |
| PDF fidèle sur Vercel (pas de LibreOffice, Chromium lourd) | Moyenne | PDF natif `pdfmake` ; pas de conversion PPTX→PDF en V1 |
| `exceljs` peu maintenu (dernière version 4.4.0) | Faible à moyenne | Isolé dans `exports/xlsx` ; remplaçable sans impact ailleurs |
| Coûts IA non maîtrisés | Moyenne | Plafonds vérifiés avant appel ; IA désactivée par défaut (budget 0) tant que vous n'avez pas fixé de plafond |
| Docker indisponible dans cet environnement cloud | Faible | Tests RLS sur PostgreSQL 16 local avec un simulacre Supabase (déjà opérationnel) + projet Supabase de développement en ligne |
| Vous n'êtes pas développeur : dépendance au prestataire / à l'IA | Élevée (stratégique) | Code standard, documentation à jour, CI automatique, exports de données, décisions tracées |

## 8. Arborescence cible

```
mind-impact-studio/
├── CLAUDE.md                     règles de travail pour Claude Code
├── README.md                     installation et usage
├── .env.example                  noms des variables, jamais de valeurs
├── .github/workflows/ci.yml      lint, typecheck, tests, tests RLS, build à chaque push
├── docs/
│   ├── PRODUCT_SPEC.md  ARCHITECTURE.md  DATABASE.md  SECURITY.md  ROADMAP.md
│   └── decisions/                ADR-001-…md : une décision = un fichier
├── supabase/
│   ├── config.toml
│   ├── migrations/               SQL versionné (0001_fondation.sql …)
│   ├── seed.sql                  données fictives, développement uniquement
│   └── tests/                    tests d'isolation RLS (exécutés en CI)
├── src/
│   ├── app/
│   │   ├── (public)/connexion/              page de connexion, MFA
│   │   ├── (app)/layout.tsx                 garde d'authentification + navigation latérale
│   │   ├── (app)/cockpit/
│   │   ├── (app)/studio/                    liste des dossiers
│   │   ├── (app)/studio/[programId]/brief|programme|deroule|activites|evaluations|supports|exports
│   │   ├── (app)/bibliotheque/
│   │   ├── (app)/administration/            profil, organisation, consommation IA, journal
│   │   └── api/exports/[jobId]/route.ts     statut et téléchargement (URL signée)
│   ├── modules/
│   │   ├── identity/      schemas.ts  service.ts  repository.ts  actions.ts  *.test.ts
│   │   ├── library/
│   │   ├── studio/
│   │   │   ├── engine/    moteur déterministe : durées, séquences, pauses (porté du Python)
│   │   │   └── …
│   │   ├── exports/       (voir §6)
│   │   ├── cockpit/
│   │   └── crm/ missions/ pilotage/ adoption/   créés seulement à leur lot (P1/P2)
│   ├── server/            "server-only" : jamais importable côté navigateur
│   │   ├── env.ts         lecture et validation des variables d'environnement
│   │   ├── auth/          getSession, requireRole
│   │   ├── db/            client.ts (session utilisateur), admin.ts (clé service, usage restreint), types.ts (générés)
│   │   ├── ai/            (voir §4)
│   │   ├── storage/       upload contrôlé, URL signées
│   │   ├── jobs/
│   │   ├── audit/
│   │   └── errors.ts      erreurs métier → messages compréhensibles
│   ├── components/        ui/ (shadcn), layout/, forms/
│   └── lib/               fonctions pures partagées : montants en centimes, dates Europe/Paris, durées
└── tests/e2e/             parcours Playwright (connexion, isolation, création de dossier…)
```

Règle de dépendance : `app → modules → server`. Un module n'importe jamais l'interface ; `server/` n'importe jamais un module. Vérifié par une règle ESLint.
