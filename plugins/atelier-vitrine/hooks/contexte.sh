#!/usr/bin/env bash
# Au début d'une session (et après une compaction) : dit à l'agent ce que vitrine peut montrer d'ici, pour qu'il s'en
# serve de lui-même quand une réponse se lit mieux en page qu'en texte de terminal. Rien n'est dit hors d'un terminal
# (app de bureau, sessions sans écran) : vitrine n'y a pas de panneau.

rex_bin=rex
if [ -n "${REX_BIN_DIR:-}" ] && [ -x "$REX_BIN_DIR/rex" ]; then
  rex_bin=$REX_BIN_DIR/rex
fi

# le skill textured (même marketplace) : installé à la main, sinon par le plugin textured (nommé atelier jusqu'au
# 05/12/2026) ; du cache, la version la plus récente (l'ancienne y reste quelques jours après une mise à jour)
textured=
if [ -f "$HOME/.claude/skills/textured/textured.py" ]; then
  textured=$HOME/.claude/skills/textured/textured.py
else
  # shellcheck disable=SC2012  # tri par date : find ne le fait pas sous macOS ; les noms du cache sont sans retour à la ligne
  textured=$(ls -td "$HOME"/.claude/plugins/cache/*/textured/*/ "$HOME"/.claude/plugins/cache/*/atelier/*/ 2>/dev/null |
    while IFS= read -r d; do
      if [ -f "${d}skills/textured/textured.py" ]; then printf '%s' "${d}skills/textured/textured.py"; break; fi
    done)
fi

# Texte court : il entre dans le contexte de chaque session (et revient après une compaction).
if command -v terminal-browser >/dev/null 2>&1 && { [ -n "${REX_BLOCK:-}" ] || [ -n "${TMUX:-}" ] || [ -n "${KITTY_WINDOW_ID:-}" ] \
    || [ -n "${WEZTERM_PANE:-}" ] || [ -n "${GHOSTTY_RESOURCES_DIR:-}" ] || [ "${TERM_PROGRAM:-}" = iTerm.app ]; }; then
  cat <<'FIN'
`vitrine <fichier.html | url | port>` affiche une page dans un panneau à droite de cette conversation (toujours le même ; une page déjà ouverte y est rechargée).
- S'en servir sans attendre la demande quand la réponse se lit mieux en page : formules, équations chimiques, molécules, schémas, grands tableaux, graphiques, page web, site local. Pas pour une réponse courte.
FIN
  if [ -n "$textured" ]; then
    printf '%s\n' "- Page à écrire (explication, cours, note) : skill textured, pas de HTML à la main ; \`python3 \"$textured\" page.md --ouvrir\` la construit et l'affiche dans le panneau."
  fi
  cat <<'FIN'
- Page affichée : dans le terminal, trois à cinq lignes et un renvoi au panneau, sans recopier la page. La lire ou la manipuler : skill terminal-browser. `vitrine --fermer` ferme le panneau.
FIN
elif [ -n "${REX_BLOCK:-}" ] && command -v "$rex_bin" >/dev/null 2>&1; then
  cat <<'FIN'
`vitrine <fichier.html | url>` ouvre une page dans le navigateur de l'ordinateur où tourne l'app Rex, devant lequel est l'utilisateur (pas de panneau ici). À réserver aux pages qu'il doit voir : formules, schémas, molécules, document produit.
FIN
fi
exit 0
