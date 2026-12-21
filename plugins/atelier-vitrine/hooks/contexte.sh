#!/usr/bin/env bash
# Au début d'une session (et après une compaction) : dit à l'agent ce que vitrine peut montrer d'ici, pour qu'il s'en
# serve de lui-même quand une réponse se lit mieux en page qu'en texte de terminal. Rien n'est dit hors d'un terminal
# (app de bureau, sessions sans écran) : vitrine n'y a pas de panneau.

rex_bin=rex
if [ -n "${REX_BIN_DIR:-}" ] && [ -x "$REX_BIN_DIR/rex" ]; then
  rex_bin=$REX_BIN_DIR/rex
fi

# le skill cassetin (même marketplace) : installé à la main, sinon par le plugin cassetin ; du cache, la version la plus récente (l'ancienne y reste quelques jours après une mise à jour)
cassetin=
if [ -f "$HOME/.claude/skills/cassetin/cassetin.py" ]; then
  cassetin=$HOME/.claude/skills/cassetin/cassetin.py
else
  # tri par numéro de version : la date d'un dossier change quand Claude Code le marque comme remplacé
  cassetin=$(for f in "$HOME"/.claude/plugins/cache/*/cassetin/*/skills/page/cassetin.py; do
      [ -f "$f" ] || continue
      v=${f%/skills/page/cassetin.py}
      printf '%s\t%s\n' "${v##*/}" "$f"
    done | sort -t. -k1,1nr -k2,2nr -k3,3nr | head -n 1 | cut -f 2-)
fi

# Texte court : il entre dans le contexte de chaque session (et revient après une compaction).
if command -v terminal-browser >/dev/null 2>&1 && { [ -n "${REX_BLOCK:-}" ] || [ -n "${TMUX:-}" ] || [ -n "${KITTY_WINDOW_ID:-}" ] \
    || [ -n "${WEZTERM_PANE:-}" ] || [ -n "${GHOSTTY_RESOURCES_DIR:-}" ] || [ "${TERM_PROGRAM:-}" = iTerm.app ]; }; then
  cat <<'FIN'
`vitrine <fichier.html | url | port>` affiche une page dans un panneau à droite de cette conversation (toujours le même ; une page déjà ouverte y est rechargée).
- S'en servir sans attendre la demande quand la réponse se lit mieux en page : formules, équations chimiques, molécules, schémas, grands tableaux, graphiques, page web, site local. Pas pour une réponse courte.
FIN
  if [ -n "$cassetin" ]; then
    printf '%s\n' "- Page à écrire (explication, cours, note) : skill cassetin, pas de HTML à la main ; \`python3 \"$cassetin\" page.md --ouvrir\` la construit et l'affiche dans le panneau."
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
