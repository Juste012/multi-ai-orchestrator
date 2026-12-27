# Installation et publication

## Publier sur GitHub
1. Créez un dépôt **vide** nommé `multi-ai-orchestrator` sur github.com (sans README ni licence).
2. Décompressez l'archive, mettez votre nom dans `LICENSE`, puis :
```bash
cd multi-ai-orchestrator
git init -b main
git add .
git status            # vérifiez : aucun .env, config.json ni history/
git commit -m "Initial version"
git remote add origin https://github.com/Juste012/multi-ai-orchestrator.git
git push -u origin main
```

## Installer dans Muse
Le format suivi : un dossier dans `~/workspace/skills/`. Aucune commande officielle d'installation depuis GitHub n'a été trouvée.
```bash
git clone https://github.com/Juste012/multi-ai-orchestrator.git
cd multi-ai-orchestrator
python3 bin/setup.py
python3 ~/workspace/skills/multi-ai-orchestrator/bin/doctor.py
```
Demandez ensuite à Muse : « Liste mes skills » et vérifiez que `multi_ai_orchestrator` apparaît (ouvrez une nouvelle conversation si besoin).

## Hors Muse (Linux, macOS, Windows 10/11)
Muse exécute les skills sur son environnement Linux. Pour tester chez vous, exportez une clé puis lancez la CLI.
```bash
export OPENAI_API_KEY="..."          # Linux, macOS
$env:OPENAI_API_KEY="..."            # Windows PowerShell (utilisez `py` au lieu de `python3`)
python3 bin/orchestrator.py models openai
```
Windows et macOS n'ont pas été testés.

## Désinstaller
```bash
rm -rf ~/workspace/skills/multi-ai-orchestrator
rm -rf ~/workspace/multi-ai-data     # efface aussi la configuration et l'historique
```
Demandez aussi à Muse de supprimer les identifiants `custom.openai`, `custom.anthropic`, `custom.gemini`, `custom.deepseek`.
