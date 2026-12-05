---
name: tokens
description: Montre la consommation de Claude Code (ccusage) en page TeXtured dans le panneau de vitrine — coût par jour, par modèle, par projet, sessions les plus coûteuses, bloc de 5 h en cours. Seulement sur « /tokens ».
disable-model-invocation: true
argument-hint: "[jours, 14 par défaut]"
allowed-tools: Bash(python3 "${CLAUDE_SKILL_DIR}/tokens.py"*)
---

Bilan de la page, construite par `tokens.py` (ccusage, puis textured) et ouverte dans le panneau de vitrine :

!`python3 "${CLAUDE_SKILL_DIR}/tokens.py" $ARGUMENTS 2>&1`

Réponds en deux ou trois lignes : la ligne « résumé » ci-dessus et un renvoi au panneau, sans recopier la page ni
la commenter. Si le bilan contient une ligne « tokens : » (ccusage ou textured en échec), donne l'erreur en une ligne.
Si le bilan est vide (commande non exécutée), lance `python3 "${CLAUDE_SKILL_DIR}/tokens.py" $ARGUMENTS` avec Bash.
