# Mind Impact Studio : sécurité et confidentialité

> Statut : cadrage. Les mesures marquées ✅ sont déjà vérifiées par un test sur le brouillon SQL ; les autres sont des engagements de mise en œuvre par lot.

## 1. Contrôle d'accès

| Mesure | Lot | État |
|---|---|---|
| RLS activée sur toutes les tables, basée sur une appartenance active à l'organisation | L1 | ✅ testé (T1-T5) |
| Rôles : owner, admin, trainer, viewer ; écriture réservée owner/admin/trainer ; suppression owner/admin | L1 | ✅ testé (T4) |
| Rattachements inter-organisations impossibles (clés composites) | L1 | ✅ testé (T3) |
| Vérification serveur de la session et du rôle à chaque action ; rôle jamais lu depuis le navigateur | L1 | À implémenter |
| Inscription publique désactivée ; MFA obligatoire pour owner | L1 | À implémenter (D8) |
| Bucket de documents privé, chemin préfixé par l'organisation, URLs signées courtes | L2 | ✅ politique testée (T1d, T2b) ; URLs signées à implémenter |
| Fichiers : taille max 50 Mo, liste blanche de types, empreinte SHA-256 | L2 | Contraintes en base ✅ ; contrôle serveur à implémenter |
| Antivirus des fichiers déposés par des clients | L8 | Reporté : en V1, seul le dirigeant dépose des fichiers |

## 2. Secrets

- Aucune clé secrète dans le navigateur, le dépôt Git, les journaux ou les fichiers exportés.
- Seules les variables préfixées `NEXT_PUBLIC_` atteignent le navigateur : uniquement l'URL Supabase et la clé publique (anon), protégées par la RLS.
- Clé service Supabase et clés IA : variables d'environnement serveur (Vercel), lues uniquement via `server/env.ts` marqué `server-only`. Un import accidentel côté navigateur fait échouer la compilation.
- Contrôle automatique en CI : recherche de motifs de clés dans le code compilé envoyé au navigateur.
- `.env*` exclus de Git ; `.env.example` ne contient que des noms.
- Rotation des clés documentée (procédure en L1).

## 3. Données personnelles et IA

- Minimisation : seules les données nécessaires à la tâche sont envoyées. Un brief de formation ne contient en principe aucune donnée personnelle ; les noms de stagiaires (P1) ne sont jamais envoyés à l'IA.
- Filtre serveur (`server/ai/policy.ts`) avant envoi : taille maximale, retrait des adresses e-mail et numéros de téléphone détectés.
- Mention visible dans l'interface au moment d'une génération : « Ce contenu sera envoyé à [fournisseur] ».
- Contenu importé (documents) traité comme **donnée**, jamais comme instruction : protection contre l'injection de consignes.
- Entrées IA non stockées (empreinte uniquement) ; sorties brutes purgées selon D6.
- Registre des sous-traitants (Supabase, Vercel, Anthropic, OpenAI) avec région et durée de conservation : à compléter avec vos contrats (D3, D4).

## 4. Actions sensibles

Confirmation explicite obligatoire avant : suppression, partage client (`visibility = client_shared`), envoi externe, modification financière. Chaque action sensible est écrite dans `audit_logs` (acteur imposé côté serveur, journal non modifiable — ✅ testé T6).

## 5. Sauvegarde et continuité

- Développement : plan gratuit, données fictives uniquement.
- Production : Supabase Pro (sauvegardes quotidiennes) + export indépendant hebdomadaire de la base et des fichiers critiques.
- Test de restauration avant toute ouverture à des clients ; objectifs RPO/RTO à définir à ce moment.

## 6. Ce qui n'est PAS couvert en V1 (à dire clairement aux futurs clients)

Conformité Qualiopi non garantie par le logiciel seul ; pas de signature électronique ni d'émargement probant ; pas de facturation réglementaire ni de comptabilité ; pas d'audit de sécurité externe avant L8.
