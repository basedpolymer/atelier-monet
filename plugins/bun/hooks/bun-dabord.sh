#!/usr/bin/env bash
# bun d'abord : avant chaque commande Bash de l'agent, repère npx, node fichier.js, npm, yarn et pnpm en tête de
# commande (ou après &&, ||, ;, |, &) et refuse une première fois en donnant l'équivalent bun.
#
# Laisse passer :
#   - la même commande relancée dans la session (bun a échoué, ou l'outil exige node) : rien ne boucle ;
#   - une commande qui porte le marqueur « # sans-bun » ;
#   - node, npm… après « || » derrière bun (repli prévu : « bun x.ts || node x.js ») ;
#   - l'installation dans un projet qui a déjà son gestionnaire (package-lock.json, npm-shrinkwrap.json, yarn.lock,
#     pnpm-lock.yaml, ou un champ packageManager autre que bun, dans le dossier ou au-dessus) ; ses scripts, eux,
#     tournent avec « bun run » ;
#   - tout, si bun n'est pas installé, ou si ni jq ni python3 ne peuvent lire l'entrée.
#
# Entrée : le JSON du hook PreToolUse (session_id, cwd, tool_input.command). Sortie : rien, ou un refus
# (permissionDecision deny) dont la raison dit la commande bun. État : $TMPDIR/bun-monet/<session>, l'empreinte des
# commandes déjà refusées (avec leur dossier).

entree=$(cat)
case $entree in
  *npx*|*node*|*npm*|*yarn*) ;;   # *npm* couvre pnpm
  *) exit 0 ;;
esac
command -v bun >/dev/null 2>&1 || [ -x "$HOME/.bun/bin/bun" ] || exit 0

# session, dossier de travail, puis la commande (sur plusieurs lignes peut-être)
if command -v jq >/dev/null 2>&1; then
  lu=$(printf '%s' "$entree" | jq -r '(.session_id // ""), (.cwd // ""), (.tool_input.command // "")' 2>/dev/null) || exit 0
elif command -v python3 >/dev/null 2>&1; then
  lu=$(printf '%s' "$entree" | python3 -I -c '
import json, sys
d = json.load(sys.stdin)
print(d.get("session_id") or ""); print(d.get("cwd") or "")
sys.stdout.write((d.get("tool_input") or {}).get("command") or "")' 2>/dev/null) || exit 0
else
  exit 0
fi
session=${lu%%$'\n'*}; lu=${lu#*$'\n'}
cwd=${lu%%$'\n'*}; commande=${lu#*$'\n'}
[ -n "$commande" ] || exit 0

case $commande in *'# sans-bun'*) exit 0 ;; esac

etat_dir=${TMPDIR:-/tmp}
etat_dir=${etat_dir%/}/bun-monet
etat=$etat_dir/$(printf '%s' "${session:-sans-session}" | tr -c 'A-Za-z0-9._-' '_')
empreinte=$(printf '%s\n%s' "$cwd" "$commande" | cksum)
if [ -f "$etat" ] && grep -qxF "$empreinte" "$etat"; then
  exit 0
fi

# Gestionnaire du projet qui contient $1 : npm, yarn, pnpm, ou rien (bun, ou pas de projet). On remonte jusqu'à la
# racine du dépôt ou à $HOME : dans un monorepo, le fichier de verrou est à la racine.
gestionnaire() {
  local d=$1 pm
  while [ -n "$d" ]; do
    if [ -f "$d/package-lock.json" ] || [ -f "$d/npm-shrinkwrap.json" ]; then echo npm; return; fi
    if [ -f "$d/yarn.lock" ]; then echo yarn; return; fi
    if [ -f "$d/pnpm-lock.yaml" ]; then echo pnpm; return; fi
    if [ -f "$d/package.json" ]; then
      pm=$(sed -n 's/.*"packageManager"[[:space:]]*:[[:space:]]*"\([a-z]*\).*/\1/p' "$d/package.json" | head -n 1)
      if [ -n "$pm" ] && [ "$pm" != bun ]; then echo "$pm"; return; fi
    fi
    if [ -e "$d/.git" ] || [ "$d" = "$HOME" ] || [ "$d" = / ]; then return; fi
    d=${d%/*}; [ -n "$d" ] || d=/
  done
}

# Le package.json le plus proche de $2 a-t-il un script $1 ? (« yarn build », « pnpm dev »)
a_un_script() {
  local d=$2
  while [ -n "$d" ]; do
    if [ -f "$d/package.json" ]; then
      grep -q "\"$1\"[[:space:]]*:" "$d/package.json"; return
    fi
    if [ "$d" = "$HOME" ] || [ "$d" = / ]; then return 1; fi
    d=${d%/*}; [ -n "$d" ] || d=/
  done
  return 1
}

# Arguments d'une installation, traduits pour bun add : sets paquets (y a-t-il des noms ?), global, args
traduire_args() {
  local a
  paquets=; global=; args=
  set -f
  # shellcheck disable=SC2086  # découpage voulu en mots
  set -- $1
  set +f
  for a in "$@"; do
    case $a in
      -g|--global) global=1 ;;
      -D|--save-dev|--dev) args="$args -d" ;;
      -E|--save-exact|--exact) args="$args -E" ;;
      -O|--save-optional|--optional) args="$args --optional" ;;
      -S|--save|-P|--save-prod|--prod) ;;
      -*) args="$args $a" ;;
      *) paquets=1; args="$args $a" ;;
    esac
  done
  args=${args# }
}

# Équivalent bun d'un segment (outil, reste) dans le dossier $dossier : sets proposition, vide si le segment passe
proposer() {
  local outil=$1 reste=$2 verbe suite pm
  proposition=
  verbe=${reste%%[[:space:]]*}
  suite=${reste#"$verbe"}; suite=${suite#"${suite%%[![:space:]]*}"}
  case $outil in
    npx)
      while :; do
        case $verbe in
          -y|--yes|-q|--quiet) verbe=${suite%%[[:space:]]*}; suite=${suite#"$verbe"}; suite=${suite#"${suite%%[![:space:]]*}"} ;;
          *) break ;;
        esac
      done
      [ -n "$verbe" ] && proposition="bunx $verbe${suite:+ $suite}" ;;
    node)
      case $verbe in
        ''|-*) ;;
        *.js|*.mjs|*.cjs|*.ts|*.mts|*.cts|*.jsx|*.tsx) proposition="bun $reste" ;;
        /*) [ -f "$verbe" ] && proposition="bun $reste" ;;
        *) [ -f "$dossier/$verbe" ] && proposition="bun $reste" ;;
      esac ;;
    npm|yarn|pnpm)
      pm=$(gestionnaire "$dossier")
      case $outil:$verbe in
        npm:install|npm:i|npm:in|npm:ins|npm:inst|npm:isntall|npm:add|npm:ci|yarn:|yarn:install|yarn:add|pnpm:install|pnpm:i|pnpm:add)
          traduire_args "$suite"
          if [ -n "$global" ]; then proposition="bun add -g${args:+ $args}"
          elif [ -n "$pm" ]; then return
          elif [ -n "$paquets" ]; then proposition="bun add $args"
          else proposition="bun install"
          fi ;;
        yarn:global)
          case $suite in add\ *) traduire_args "${suite#add }"; proposition="bun add -g${args:+ $args}" ;; esac ;;
        npm:uninstall|npm:remove|npm:rm|npm:r|npm:un|yarn:remove|pnpm:remove|pnpm:rm|pnpm:uninstall|pnpm:un)
          [ -n "$pm" ] || proposition="bun remove${suite:+ $suite}" ;;
        npm:update|npm:up|npm:upgrade|yarn:upgrade|yarn:up|pnpm:update|pnpm:up|pnpm:upgrade)
          [ -n "$pm" ] || proposition="bun update${suite:+ $suite}" ;;
        npm:run|npm:run-script|npm:rum|npm:urn|yarn:run|pnpm:run|pnpm:run-script)
          [ -n "$suite" ] && proposition="bun run $suite" ;;
        npm:test|npm:tst|npm:t|yarn:test|pnpm:test|pnpm:t|npm:start|yarn:start|pnpm:start|npm:stop|npm:restart)
          case $verbe in t|tst) verbe='test' ;; esac
          proposition="bun run $verbe${suite:+ $suite}" ;;
        npm:exec|npm:x|yarn:dlx|pnpm:dlx|pnpm:exec)
          [ -n "$suite" ] && proposition="bunx $suite" ;;
        npm:create|yarn:create|pnpm:create)
          [ -n "$suite" ] && proposition="bun create $suite" ;;
        npm:init|yarn:init|pnpm:init)
          case $suite in
            ''|-*) proposition="bun init${suite:+ $suite}" ;;
            *) proposition="bun create $suite" ;;
          esac ;;
        yarn:*|pnpm:*)
          case $verbe in
            ''|-*) ;;
            *) a_un_script "$verbe" "$dossier" && proposition="bun run $verbe${suite:+ $suite}" ;;
          esac ;;
      esac ;;
  esac
}

# Découpe en segments, hors guillemets et commentaires : « opérateur<TAB>segment » par ligne
segments=$(printf '%s' "$commande" | awk '
function sortir() { gsub(/[[:cntrl:]]/, " ", seg); print op "\t" seg; seg = "" }
BEGIN { RS = "\001"; op = "debut"; apos = sprintf("%c", 39) }
{
  s = $0; n = length(s); seg = ""; q = ""
  for (i = 1; i <= n; i++) {
    c = substr(s, i, 1)
    if (q != "") {
      if (c == "\\" && q == "\"") { seg = seg c substr(s, i + 1, 1); i++; continue }
      if (c == q) q = ""
      seg = seg c; continue
    }
    if (c == "\\") { seg = seg c substr(s, i + 1, 1); i++; continue }
    if (c == apos || c == "\"") { q = c; seg = seg c; continue }
    if (c == "#" && (seg == "" || substr(seg, length(seg), 1) ~ /[ \t]/)) {
      while (i <= n && substr(s, i, 1) != "\n") i++
      i--; continue
    }
    deux = substr(s, i, 2)
    if (deux == "&&" || deux == "||") { sortir(); op = deux; i++; continue }
    if (c == "&" && (substr(s, i - 1, 1) ~ /[<>]/ || substr(s, i + 1, 1) == ">")) { seg = seg c; continue }
    if (c ~ /[;|&\n()`]/) { sortir(); op = (c == "\n") ? ";" : c; continue }
    seg = seg c
  }
  sortir()
}')

dossier=${cwd:-$PWD}
precedent=
raisons=
while IFS= read -r ligne; do
  op=${ligne%%$'\t'*}
  seg=${ligne#*$'\t'}
  seg=${seg#"${seg%%[![:space:]]*}"}
  seg=${seg%"${seg##*[![:space:]]}"}
  [ -n "$seg" ] || continue

  # préfixes : VAR=valeur, env, sudo, time, exec, command, nohup
  prefixe='' reste=$seg
  while :; do
    mot=${reste%%[[:space:]]*}
    case $mot in
      env|sudo|time|exec|command|nohup|builtin|[A-Za-z_]*=*)
        case $mot in *=*) case ${mot%%=*} in *[!A-Za-z0-9_]*) break ;; esac ;; esac
        prefixe="$prefixe$mot "
        reste=${reste#"$mot"}; reste=${reste#"${reste%%[![:space:]]*}"} ;;
      *) break ;;
    esac
  done
  outil=${mot##*/}
  reste=${reste#"$mot"}; reste=${reste#"${reste%%[![:space:]]*}"}

  if [ "$outil" = cd ]; then
    cible=${reste%%[[:space:]]*}
    cible=${cible#[\"\']}; cible=${cible%[\"\']}
    case $cible in
      '~'*) cible=$HOME${cible#'~'} ;;
      '') cible=$HOME ;;
    esac
    case $cible in
      /*) dossier=$cible ;;
      *) dossier=$dossier/$cible ;;
    esac
  fi

  if [ "$op" = '||' ] && { [ "$precedent" = bun ] || [ "$precedent" = bunx ]; }; then
    precedent=$outil; continue
  fi
  precedent=$outil

  case $outil in npx|node|npm|yarn|pnpm) ;; *) continue ;; esac
  proposer "$outil" "$reste"
  [ -n "$proposition" ] || continue
  [ ${#seg} -le 160 ] || seg="${seg:0:157}…"
  raisons="${raisons:+$raisons ; }\`$seg\` → \`$prefixe$proposition\`"
done <<EOF
$segments
EOF

[ -n "$raisons" ] || exit 0

mkdir -p "$etat_dir" 2>/dev/null && printf '%s\n' "$empreinte" >> "$etat"

raison="bun d'abord : $raisons. Si bun ne convient pas (échec, outil qui exige node, projet qui garde son gestionnaire), relance la même commande telle quelle : elle passera (ou ajoute \`# sans-bun\` à la fin)."
raison=${raison//\\/\\\\}
raison=${raison//\"/\\\"}
printf '{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":"%s"}}\n' "$raison"
exit 0
