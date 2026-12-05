# atelier-monet

*English: [README.en.md](README.en.md).*

Les skills et outils que j'utilise avec mes agents IA, réunis en un marketplace de plugins Claude Code.

| Outil | Genre | Ce qu'il fait |
|---|---|---|
| [textured](plugins/textured/skills/textured) | skill | documents, rapports et cours complets en HTML au style LaTeX : formules, jouets interactifs, priorités de révision, PDF A4, couvertures ; exemple en ligne : [basedpolymer.eu/textured](https://basedpolymer.eu/textured) |
| [atelier-vitrail](plugins/atelier-vitrail) | thème | Claude Code aux couleurs de Catppuccin (Latte le jour, Frappé la nuit), sur un fond animé en caractères ASCII, tiré au sort à chaque session |
| [atelier-vitrine](plugins/atelier-vitrine) | commande, skill et hook | un panneau à côté de l'agent dans le terminal ([terminal-browser](https://terminal-browser.sh)) : l'agent y montre de lui-même une page TeXtured, un schéma, une molécule, un site local ; ailleurs, le navigateur de l'ordinateur où l'on est ; `/tokens` y montre la consommation de Claude Code (ccusage) |
| [bun](plugins/bun) | hook | bun d'abord : `npx`, `node fichier.js`, `npm`, `yarn` et `pnpm` sont refusés une première fois avec la commande bun équivalente ; la même commande relancée passe, un projet qui a son gestionnaire le garde pour installer |
| [rex](plugins/rex) | hook | le hook de session de Rex, réservé aux sessions principales : un `claude -p` lancé par un agent hérite du volet Rex, et sans ce garde il renomme la session du parent |

## textured

![Une page TeXtured, avec sa couverture](docs/textured/document.jpg)

![Une page dans six encres](docs/textured/encres.jpg)

![Planche des couvertures d'un même document](docs/textured/couvertures.jpg)

## atelier-vitrail

![L'app de bureau Claude avec le thème, de jour](plugins/atelier-vitrail/docs/app-jour.webp)

![La même conversation de nuit](plugins/atelier-vitrail/docs/app-nuit.webp)

## Installation

Dans une session Claude Code :

```
/plugin marketplace add basedpolymer/atelier-monet
/plugin install textured@monet
/plugin install atelier-vitrail@monet
/plugin install atelier-vitrine@monet
/plugin install bun@monet
/plugin install rex@monet
```

Depuis un shell : `claude plugin marketplace add basedpolymer/atelier-monet`, puis
`claude plugin install textured@monet`. Dans l'app de bureau, où `/plugin` ne s'exécute pas : + à côté de la
zone de saisie, Plugins, Add marketplace avec `basedpolymer/atelier-monet`, puis Add plugin. Mettre à jour :
`/plugin marketplace update monet`.

Chaque outil s'installe aussi sans plugin ; son README dit comment.

## Organisation

- `plugins/<outil>/` : un plugin par outil, avec son `.claude-plugin/plugin.json` et ses composants (`skills/`,
  `hooks/`…), listés dans `.claude-plugin/marketplace.json`.
- `docs/` : les visuels des README, hors des plugins (ils ne sont pas installés avec eux).
- Ajouter un outil : un dossier `plugins/<nom>/` (un skill seul va dans `plugins/<nom>/skills/<nom>/`), une entrée
  dans `marketplace.json` et dans le tableau ci-dessus, puis `claude plugin validate .`.

## Licences

Chaque outil garde la sienne, dans son dossier.
