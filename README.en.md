# atelier-monet

*Français : [README.md](README.md).*

The skills and tools I use with my AI agents, gathered in a Claude Code plugin marketplace.

| Tool | Kind | What it does |
|---|---|---|
| [textured](plugins/textured/skills/textured) | skill | LaTeX-style HTML documents, reports and full courses: formulas, interactive figures, revision priorities, A4 PDF, covers; live example: [basedpolymer.eu/textured](https://basedpolymer.eu/textured/en) |
| [atelier-vitrail](plugins/atelier-vitrail) | theme | Claude Code in Catppuccin colours (Latte by day, Frappé by night), over an animated ASCII background drawn afresh for each session |
| [atelier-vitrine](plugins/atelier-vitrine) | command, skill and hook | a panel next to the agent in the terminal ([terminal-browser](https://terminal-browser.sh)): the agent shows a TeXtured page, a diagram, a molecule or a local site there on its own; elsewhere, the browser of the computer you sit at; `/tokens` shows Claude Code usage there (ccusage) |
| [bun](plugins/bun) | hook | bun first: `npx`, `node file.js`, `npm`, `yarn` and `pnpm` are refused once with the equivalent bun command; the same command run again goes through, and a project that has its own package manager keeps it for installs |
| [rex](plugins/rex) | hook | Rex's session hook, for main sessions only: a `claude -p` started by an agent inherits the Rex pane, and without this guard it renames the parent's session |

The tools' instructions and interfaces are in French; Claude follows them whatever language you write in.

## textured

![A TeXtured page with its cover](docs/textured/document.jpg)

![One page in six inks](docs/textured/encres.jpg)

![Covers of one document](docs/textured/couvertures.jpg)

## atelier-vitrail

![The Claude desktop app with the theme, by day](plugins/atelier-vitrail/docs/app-jour.webp)

![The same conversation by night](plugins/atelier-vitrail/docs/app-nuit.webp)

## Install

In a Claude Code session:

```
/plugin marketplace add basedpolymer/atelier-monet
/plugin install textured@monet
/plugin install atelier-vitrail@monet
/plugin install atelier-vitrine@monet
/plugin install bun@monet
/plugin install rex@monet
```

From a shell: `claude plugin marketplace add basedpolymer/atelier-monet`, then
`claude plugin install textured@monet`. In the desktop app, where `/plugin` does not run: + next to the input
box, Plugins, Add marketplace with `basedpolymer/atelier-monet`, then Add plugin. Update with
`/plugin marketplace update monet`.

Each tool also installs without the plugin system; its README says how.

## Layout

- `plugins/<tool>/`: one plugin per tool, with its `.claude-plugin/plugin.json` and components (`skills/`, `hooks/`…),
  listed in `.claude-plugin/marketplace.json`.
- `docs/`: the READMEs' visuals, outside the plugins (not installed with them).

## Licenses

Each tool keeps its own, in its folder.
