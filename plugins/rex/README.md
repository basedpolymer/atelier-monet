# rex

Le hook de session de Rex, réservé aux sessions principales.

Rex installe dans `~/.claude/settings.json` un hook `SessionStart` qui donne à l'agent le contexte de son volet
(`REX_BLOCK`, `REX_SERVER`) et lui demande de nommer la session d'après sa tâche. Un `claude -p` lancé depuis
l'outil Bash d'un agent hérite de ces variables : le hook lui donne le même contexte, et le sous-agent renomme la
session du parent.

Ce plugin lance le même hook (`rex __internal session-start --agent claude`), sauf quand un autre processus
`claude` figure parmi les ancêtres de la session : un sous-agent ne reçoit alors aucune consigne Rex.

## Installation

Dans une session Claude Code :

```
/plugin marketplace add basedpolymer/atelier-monet
/plugin install rex@monet
```

Puis retirer de `~/.claude/settings.json` l'entrée `SessionStart` que Rex y a mise (celle qui contient
`__internal session-start`) : sinon le contexte arrive deux fois, et une fois sans garde. `rex skill setup` la
remet ; `rex skill status` affiche alors « hook missing », ce qui est attendu.

## Limites

- Le sous-agent garde `REX_BLOCK` dans son environnement : il ne reçoit plus la consigne, mais il peut encore
  lancer `rex`. Pour l'en empêcher : `claude -p … --disallowedTools "Bash(rex *)"`.
- Rex est cherché dans `$REX_BIN_DIR`, dans `/Applications/Rex.app`, puis dans le `PATH` ; sans lui, le hook ne
  dit rien.

Dépendances : sh et ps (macOS, Linux).

## Licence

MIT (`LICENSE`).
