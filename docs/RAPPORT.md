# Rapport de vérification

## Sources des conventions
- Archive **non officielle** `win4r/MuseAI-Skills` : `skill-creator/SKILL.md` et `authoring_guide.md` (dossier en kebab-case, `name` en snake_case, `~/workspace/skills/`, sections Purpose/Tooling/Auth/Operating Rules, outils dans `bin/`, `credentials.request_api_access`).
- Interface de `dynamic_credentials.py` déduite d'exemples communautaires (`Anil-matcha/awesome-muse-connectors`), pas d'une documentation officielle.

## Testé (Python 3.12, réponses simulées)
20 tests : quatre fournisseurs, en-têtes et hôtes, routage, parallèle avec panne partielle, chaîne, consensus, vérification, clé absente, réponse mal formée, délai, tentatives, masquage des clés, budget, historique, résumé, fichiers, CLI.
Installation par `bin/setup.py` dans un dossier temporaire, et lecture d'un faux module `dynamic_credentials`.

## Non testé
- Aucun appel réel aux API (formats écrits d'après les connaissances du développeur).
- Aucune exécution dans Muse : découverte du skill, coffre-fort, choix de l'en-tête à la création de l'identifiant, proxy de sortie.
- Python 3.11, Windows, macOS.

## Premier essai conseillé
1. Connecter une seule clé, puis `doctor.py --live`.
2. `set-model`, puis une question courte avec `ask`.
3. Répéter pour chaque fournisseur avant d'utiliser les modes combinés.
