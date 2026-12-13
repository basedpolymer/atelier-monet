# atelier-monet

**Ask Claude for a report or a course, get a page that looks typeset in LaTeX.** `textured` turns a short Markdown
source into one self-contained HTML file: pre-rendered formulas and molecules, interactive figures, light and dark
themes, A4 PDF, generative covers. Four smaller Claude Code plugins come with it.

[![A TeXtured page with its cover](docs/textured/document.jpg)](https://basedpolymer.eu/textured/en)

**[Live example](https://basedpolymer.eu/textured/en)** · install in a Claude Code session:

```
/plugin marketplace add basedpolymer/atelier-monet
/plugin install textured@monet
```

Then ask for "a report in TeXtured on …". The tools' instructions and interfaces are in French; Claude follows them
whatever language you write in.

## The plugins

| Tool | Kind | What it does |
|---|---|---|
| [textured](plugins/textured/skills/textured) | skill | LaTeX-style HTML documents, reports and full courses from a short Markdown source |
| [atelier-vitrine](plugins/atelier-vitrine) | command, skill, hook | a browser panel next to the agent in the terminal: it shows pages, diagrams, molecules and local sites there on its own; `/tokens` shows Claude Code usage |
| [atelier-vitrail](plugins/atelier-vitrail) | theme | Claude Code in Catppuccin colours over an animated ASCII background, different in each session |
| [bun](plugins/bun) | hook | bun first: `npx`, `node`, `npm`, `yarn` and `pnpm` are refused once with the equivalent bun command |
| [rex](plugins/rex) | hook | Rex's session hook for main sessions only, so a nested `claude -p` no longer renames its parent's session |

## textured

![One page in six inks](docs/textured/encres.jpg)

![Covers of one document](docs/textured/couvertures.jpg)

## atelier-vitrine

![In the terminal: the agent answers in a few lines on the left, the panel shows the page it wrote on the right](plugins/atelier-vitrine/docs/panneau.webp)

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

MIT ([LICENSE](LICENSE)) unless a tool's folder says otherwise; third-party code and fonts keep their own
(`plugins/textured/skills/textured/LICENCES-TIERCES.md`).
