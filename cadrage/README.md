# Cadrage — Mind Impact Studio (lot 0)

Dossier de cadrage de la future application web Mind Impact Studio (Next.js + Supabase). Il ne modifie pas l'application Python existante de ce dépôt. Il sera déplacé dans le dépôt définitif une fois la décision D2 prise.

| Document | Contenu |
|---|---|
| [DECISIONS.md](DECISIONS.md) | **À lire en premier** : 8 arbitrages attendus |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Architecture, choix techniques, risques, arborescence |
| [DATABASE.md](DATABASE.md) | Modèle de données, écarts avec le cahier des charges |
| [SECURITY.md](SECURITY.md) | Sécurité, secrets, données personnelles, IA |
| [ROADMAP.md](ROADMAP.md) | Lots et étapes détaillées du lot 1 |
| [PRODUCT_SPEC.md](PRODUCT_SPEC.md) | Périmètre P0 opérationnel |
| [CLAUDE.md](CLAUDE.md) | Règles de travail pour le futur dépôt |
| `sql/` | Migrations brouillon + tests d'isolation exécutables |

Tester le modèle de données (PostgreSQL 16, à lancer avec un utilisateur non root) : `bash sql/test/run_tests.sh`
