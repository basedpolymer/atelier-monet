#!/bin/sh
# Hook SessionStart : le contexte Rex (`rex __internal session-start`), seulement pour une session principale.
#
# Un `claude -p` lancé depuis l'outil Bash d'une session hérite de REX_BLOCK et REX_SERVER. Le hook de Rex lui
# donnerait le contexte du volet du parent, avec la consigne de nommer la session : il renommerait celle du parent.
# Une session est imbriquée quand un autre processus `claude` figure parmi ses ancêtres.

n=0
pid=$$
while [ -n "$pid" ] && [ "$pid" -gt 1 ]; do
  case "$(ps -o comm= -p "$pid" 2>/dev/null)" in
    claude|*/claude) n=$((n + 1)) ;;
  esac
  pid=$(ps -o ppid= -p "$pid" 2>/dev/null | tr -d ' ')
done
[ "$n" -le 1 ] || exit 0

for rex in "${REX_BIN_DIR:+$REX_BIN_DIR/rex}" \
           "/Applications/Rex.app/Contents/Helpers/Rex Server.rex/Contents/MacOS/rex" \
           "$(command -v rex 2>/dev/null)"; do
  if [ -n "$rex" ] && [ -x "$rex" ]; then
    "$rex" __internal session-start --agent claude 2>/dev/null
    exit 0
  fi
done
exit 0
