# Utilisation

Dans Muse, parlez normalement. En ligne de commande (depuis le dossier du skill) :
```bash
python3 bin/orchestrator.py status
python3 bin/orchestrator.py models anthropic
python3 bin/orchestrator.py set-model anthropic ID_DU_MODELE

echo "Explique la récursivité" > /tmp/q.txt
python3 bin/orchestrator.py ask --provider anthropic --prompt-file /tmp/q.txt --conversation cours
python3 bin/orchestrator.py auto --prompt-file /tmp/q.txt
python3 bin/orchestrator.py parallel --providers openai anthropic --prompt-file /tmp/q.txt
python3 bin/orchestrator.py chain --step "anthropic:rédige une réponse" --step "openai:cherche les erreurs" --step "deepseek:corrige" --prompt-file /tmp/q.txt
python3 bin/orchestrator.py consensus --providers openai gemini deepseek --synthesizer gemini --prompt-file /tmp/q.txt
python3 bin/orchestrator.py review --author openai --reviewer deepseek --prompt-file /tmp/q.txt
python3 bin/orchestrator.py ask --provider gemini --prompt-file /tmp/q.txt --file rapport.pdf
python3 bin/orchestrator.py history list
python3 bin/orchestrator.py history off
python3 bin/orchestrator.py history clear --conversation cours --yes
```
