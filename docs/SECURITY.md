# Sécurité et confidentialité

- **Dans Muse**, le code ne voit qu'un jeton de substitution (`hsurr:*`) fourni par le coffre-fort ; le runtime le remplace à la sortie, vers l'hôte autorisé.
- **Hors Muse**, les clés viennent des variables d'environnement et ne sont jamais écrites sur disque.
- HTTPS vers l'hôte attendu uniquement ; redirections refusées ; clés masquées dans les erreurs ; pas de journaux.
- Fichiers `.env`, clés privées et `credentials*` refusés d'après leur nom. Ce filtre ne détecte pas un secret écrit dans un fichier ordinaire : relisez avant d'envoyer.
- Réponses et fichiers balisés comme données non fiables. Cela réduit le risque d'injection de prompt sans l'éliminer.
- Aucun code généré n'est exécuté par le skill.
- L'historique est stocké **en clair** dans `~/workspace/multi-ai-data/history/`.
- Les demandes d'accord avant envoi ou suppression reposent sur les instructions de `SKILL.md` (et `--yes` pour l'effacement).
- Aucun contournement d'authentification, de CAPTCHA ou de protection : API officielles seulement.
