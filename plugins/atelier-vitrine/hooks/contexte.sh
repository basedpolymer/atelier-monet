#!/usr/bin/env bash
# Au début d'une session (et après une compaction) : dit à l'agent ce que vitrine peut montrer d'ici, pour qu'il s'en
# serve de lui-même quand une réponse se lit mieux en page qu'en texte de terminal. Rien n'est dit hors d'un terminal
# (app de bureau, sessions sans écran) : vitrine n'y a pas de panneau.

rex_bin=rex
if [ -n "${REX_BIN_DIR:-}" ] && [ -x "$REX_BIN_DIR/rex" ]; then
  rex_bin=$REX_BIN_DIR/rex
fi

# le skill textured (même marketplace) : installé à la main ou par le plugin textured (nommé atelier jusqu'au 05/12/2026)
textured=
for f in "$HOME"/.claude/skills/textured/textured.py "$HOME"/.claude/plugins/cache/*/textured/*/skills/textured/textured.py \
    "$HOME"/.claude/plugins/cache/*/atelier/*/skills/textured/textured.py; do
  if [ -f "$f" ]; then textured=$f; break; fi
done

if command -v terminal-browser >/dev/null 2>&1 && { [ -n "${REX_BLOCK:-}" ] || [ -n "${TMUX:-}" ] || [ -n "${KITTY_WINDOW_ID:-}" ] \
    || [ -n "${WEZTERM_PANE:-}" ] || [ -n "${GHOSTTY_RESOURCES_DIR:-}" ] || [ "${TERM_PROGRAM:-}" = iTerm.app ]; }; then
  cat <<'FIN'
Panneau vitrine : `vitrine <fichier.html | url | port>` affiche une page dans un panneau à droite de cette conversation (un navigateur dans le terminal). Un seul panneau, réutilisé : une page déjà ouverte y est rechargée, une autre y prend un onglet ; le curseur reste ici.
- S'en servir sans attendre qu'on le demande quand la réponse se lit mieux en page : formules, équations chimiques, molécules, schémas pas à pas, grands tableaux, graphiques (une page TeXtured : `textured.py … --ouvrir` passe par vitrine), une page web à montrer, l'aperçu d'un site local. Ne pas l'ouvrir pour une réponse courte qui tient en texte.
- La réponse du terminal reste brève : l'essentiel en quelques lignes, puis un renvoi à ce que montre le panneau.
FIN
  if [ -n "$textured" ]; then
    printf '%s\n' "- Une page à écrire pour l'occasion (explication, cours, note, rapport) : avec le skill textured, pas en HTML écrit à la main. Il rend formules, équations chimiques et molécules, de jour comme de nuit ; \`python3 \"$textured\" page.md --ouvrir\` la construit et l'affiche dans le panneau."
  fi
  cat <<'FIN'
- Pour lire ou manipuler la page affichée : skill terminal-browser (`terminal-browser action -- snapshot`, puis `terminal-browser action done`). `vitrine --fermer` ferme le panneau.
FIN
elif [ -n "${REX_BLOCK:-}" ] && command -v "$rex_bin" >/dev/null 2>&1; then
  cat <<'FIN'
vitrine : pas de panneau sur cette machine (pas de terminal-browser). `vitrine <fichier.html | url>` ouvre la page dans le navigateur de l'ordinateur où tourne l'app Rex, devant lequel est l'utilisateur (rex open). À réserver aux pages qu'il doit voir : formules, schémas, molécules, document produit. Les travaux de calcul n'en ont pas besoin.
FIN
fi
exit 0
