# bun

bun d'abord. Avant chaque commande Bash de l'agent, un hook repère `npx`, `node fichier.js`, `npm`, `yarn` et
`pnpm` (en tête de commande, ou après `&&`, `||`, `;`, `|`) et la refuse une première fois en donnant la commande bun
équivalente. L'agent relance avec bun ; si bun ne convient pas, il relance la même commande, qui passe.

| Commande de l'agent | Proposé |
|---|---|
| `npx tsc --init` | `bunx tsc --init` |
| `node script.js` | `bun script.js` |
| `npm install`, `npm i -D typescript` | `bun install`, `bun add -d typescript` |
| `npm run build`, `npm test`, `yarn build` | `bun run build`, `bun run test`, `bun run build` |
| `npm init`, `npm create vite` | `bun init`, `bun create vite` |

## Ce qui passe sans refus

- **La même commande relancée** dans la session, depuis le même dossier : bun a échoué, ou l'outil exige node. Le
  hook ne refuse qu'une fois ; rien ne boucle.
- **Le marqueur `# sans-bun`** à la fin de la commande.
- **Un repli prévu** : `bun x.ts || node x.js`.
- **L'installation dans un projet qui a déjà son gestionnaire** : `package-lock.json`, `npm-shrinkwrap.json`,
  `yarn.lock`, `pnpm-lock.yaml` ou un champ `packageManager` (autre que bun) dans le dossier de travail ou au-dessus,
  jusqu'à la racine du dépôt (`cd autre-dossier && …` est suivi). Aucun `bun.lock` n'y est créé ; ses scripts, eux,
  sont proposés en `bun run`.
- **Ce que bun ne remplace pas** : `node --version`, `node -e …`, `npm view`, `npm publish`, `yarn workspaces`…
- **Tout, si bun n'est pas installé.**

## Fonctionnement

Un hook `PreToolUse` sur Bash (`hooks/bun-dabord.sh`), qui répond par un refus (`permissionDecision: deny`) dont la
raison dit la commande bun. L'agent lit la raison et relance. Les commandes refusées sont notées (une empreinte par
ligne) dans `$TMPDIR/bun-monet/<session>`.

Le découpage suit les guillemets et les commentaires : `echo "npm install"` ou `grep "npx|node"` ne sont pas
touchés. 9 ms par commande sans rapport, 35 ms pour une commande à examiner.

Dépendances : bash, et jq ou python3 pour lire l'entrée du hook (sans l'un ni l'autre, le hook laisse tout passer).

## Installation

Dans une session Claude Code :

```
/plugin marketplace add basedpolymer/atelier-monet
/plugin install bun@monet
```

## Licence

MIT (`LICENSE`).
