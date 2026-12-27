# multi-ai-orchestrator

Skill pour [Muse](https://muse.ai) : interroger ChatGPT (API OpenAI), Claude, Gemini et DeepSeek sans quitter la conversation.

> **Coûts et confidentialité.** Les API sont payantes et facturées par chaque fournisseur, séparément des abonnements ChatGPT Plus, Claude Pro, etc. Vos messages, fichiers et historique sont envoyés aux services choisis (à plusieurs en mode parallèle, chaîne ou consensus).

## Fonctionnalités
- IA unique, choix automatique, parallèle, chaîne, consensus, vérification croisée
- Historique local (désactivable, effaçable, résumé quand il devient long)
- Fichiers texte, code, DOCX, PDF, images (selon le fournisseur)
- Délais, tentatives limitées, limite de tokens, budget estimatif
- Aucune dépendance : bibliothèque standard Python uniquement

| Fournisseur | Texte | Images | PDF |
|---|---|---|---|
| OpenAI | oui | oui | texte extrait (`pdftotext`) |
| Anthropic | oui | oui | natif |
| Gemini | oui | oui | natif |
| DeepSeek | oui | non | texte extrait (`pdftotext`) |

La compatibilité images/PDF dépend aussi du modèle que vous choisissez.

## Prérequis
Python 3.11+, git, au moins une clé API.

## Installation dans Muse
Envoyez à Muse, en remplaçant l'adresse :

> Clone https://github.com/Juste012/multi-ai-orchestrator dans un dossier temporaire, montre-moi le code, puis lance `python3 bin/setup.py` et `python3 ~/workspace/skills/multi-ai-orchestrator/bin/doctor.py`.

Ensuite : « Connecte mes clés API pour multi-ai-orchestrator », puis « Liste les modèles Claude et laisse-moi choisir ».

Détails : [installation et publication](docs/INSTALLATION.md), [configuration](docs/CONFIGURATION.md), [utilisation](docs/USAGE.md), [sécurité](docs/SECURITY.md).

## Exemples
- « Demande à Claude d'analyser ce code. »
- « Fais travailler Claude, ChatGPT et DeepSeek sur cette question et compare. »
- « Claude génère le code, ChatGPT le débogue, Gemini l'optimise. »
- « Fais vérifier la réponse de ChatGPT par DeepSeek. »

## Mise à jour
```bash
cd multi-ai-orchestrator && git pull && python3 bin/setup.py
```
La configuration et l'historique (`~/workspace/multi-ai-data/`) sont conservés.

## Limites
- Pas de streaming : la réponse arrive complète.
- L'historique ne s'applique qu'aux modes `ask` et `auto`.
- Le routage automatique suit vos préférences, ce n'est pas un classement des modèles.
- Le budget est une estimation par appel et exige que vous renseigniez les tarifs.
- Aucun contrat officiel public des skills Muse n'a été consulté (voir le rapport).

## Problèmes fréquents
| Message | Solution |
|---|---|
| `not connected` / `missing API key` | Connecter la clé (Muse) ou exporter la variable (local) |
| `no model set` | `models <fournisseur>` puis `set-model` |
| HTTP 401/403 | `doctor.py --live` ; vérifier l'hôte et l'en-tête de l'identifiant |
| HTTP 429 | Quota ou crédit épuisé chez le fournisseur |
| `timeout` | Augmenter `timeout_seconds` |
| `empty answer` | Augmenter `max_output_tokens` |

## Licence
MIT.
