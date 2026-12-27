# Configuration

Fichier : `~/workspace/multi-ai-data/config.json` (modèle : `config.example.json`). Format JSON pour éviter toute dépendance. Le dossier peut être changé avec `MAI_DATA_DIR`.

| Clé | Rôle |
|---|---|
| `providers.X.enabled` | Activer ou désactiver |
| `providers.X.model` | Identifiant du modèle (aucun préréglage) |
| `providers.X.price_input_per_mtok`, `price_output_per_mtok` | Tarifs USD par million de tokens, à recopier depuis le site du fournisseur |
| `routing.<tâche>` | Ordre de préférence : code, reasoning, writing, summary, translation, general |
| `timeout_seconds`, `max_retries` | Délai et nombre de nouvelles tentatives |
| `max_output_tokens` | Limite de réponse |
| `max_cost_usd_per_request` | Refuse l'appel si l'estimation dépasse ce montant |
| `history.enabled`, `max_chars`, `keep_recent_messages` | Historique et limite de contexte |

Ajouter un fournisseur : créer une classe dans `bin/mai/providers/` (méthodes `build`, `parse`, `list_models`), l'ajouter à `REGISTRY`, à `auth.ENV_VARS` et à `config.PROVIDER_NAMES`.
