# cassetin

*Français : [README.md](README.md) · Live example: [basedpolymer.eu/cassetin](https://basedpolymer.eu/cassetin/en)*

A Claude Code skill: a short Markdown source becomes a self-contained HTML page that looks like a LaTeX document
(MLModern, diamond rules, booktabs tables, boxes as cards laid on paper, a wordmark title, pre-rendered KaTeX, light and dark themes), or a full course:
linked chapters, interactive figures ("toys"), revision priorities. One option prints an A4 PDF, another makes the
social preview image; a cover is drawn on request.

![A cassetin page in light mode, with its cover](../../../../docs/cassetin/document.jpg)

![The same page in dark mode](../../../../docs/cassetin/sombre.jpg)

Every page has its ink, picked by Claude for the subject; the page derives its pastels from it:

![One page in six inks](../../../../docs/cassetin/encres.jpg)

A course: a priorities box at the top of each chapter, toys that follow the ink and the theme.

![A course chapter with its priorities box](../../../../docs/cassetin/cours.jpg)

![A toy: sliders and a curve](../../../../docs/cassetin/jouet.jpg)

Generative covers, and the A4 PDF:

![Covers of one document](../../../../docs/cassetin/couvertures.jpg)

![Three PDF pages](../../../../docs/cassetin/pdf.jpg)

HTML adaptation of Jonáš Dujava's LaTeX template [TeXtured](https://github.com/jdujava/TeXtured), not affiliated with
him. The skill's instructions and messages are in French; Claude follows them whatever language you write in, and
`lang: en` gives a page an English interface.

## Install

Requirements: Python 3.10+, [pandoc](https://pandoc.org), [node](https://nodejs.org); for `--pdf` and `--apercu`,
Google Chrome, otherwise Microsoft Edge (built into Windows). macOS: `brew install pandoc node`; Windows:
`winget install JohnMacFarlane.Pandoc OpenJS.NodeJS.LTS`.

As a plugin, in a Claude Code session:

```
/plugin marketplace add basedpolymer/atelier-monet
/plugin install cassetin@monet
```

Or by hand, as a personal skill (macOS, Linux):

```bash
git clone https://github.com/basedpolymer/atelier-monet.git
ln -s "$PWD/atelier-monet/plugins/cassetin/skills/page" ~/.claude/skills/cassetin
```

On Windows, copy `plugins/cassetin/skills/page` to `%USERPROFILE%\.claude\skills\cassetin`. Then ask Claude for
"a cassetin report on …", "a full cassetin course on …", or type `/cassetin:page`.

## Use it by hand

```bash
python3 cassetin.py doc.md --ouvrir      # doc.html, opened in the browser (Windows: python)
python3 cassetin.py doc.md --pdf         # and doc.pdf (A4)
python3 cassetin.py doc.md --apercu      # and doc.preview.jpg (1200 × 630, og:image)
python3 cassetin.py course/              # a whole course: index.md and its chapters
python3 cassetin.py doc.md --couverture  # with a cover (couverture.md)
python3 cassetin.py doc.md --planche     # doc.couvertures.html: the cover in every pattern
python3 cassetin.py --exporter FOLDER    # styles and fonts for a website (--assets mode), KaTeX fonts as files
```

`CASSETIN_NAVIGATEUR=/path/to/chrome` picks the browser for `--pdf` and `--apercu`. Examples: `exemple.md` (every
component), `exemples/cours/` (a two-chapter course with two toys).

## Make it yours

Where and how to publish a "shareable version" (website, translation…) goes into the website's `CLAUDE.md`, which Claude reads
when it works there; or into a `publier.md` in the skill folder if you installed the skill by hand (git ignores it, and a plugin
does not carry it).

## Change the template

`cassetin.py` assembles and checks, `biblio.py` handles the bibliography (a JSON file of references filled from DOIs, linked citations, the reference list), `couverture.py` lays out covers, `motifs.py` holds the patterns and their
catalogue, `icone.py` the favicon marks; `polices.py` (fontTools) splits each font into a base (Latin-1,
French punctuation) and a complement loaded on demand (`unicode-range`), and rewrites the `polices` block of `cassetin.css`; `assets/*.css` and `assets/cassetin.js` are split
into `/*@ name | pattern */` blocks, each embedded only when its pattern appears in the page. After a change:
`python3 tests/verifier.py --pdf` (also runs on GitHub). `SKILL.md` is read by Claude every time: keep it short and put
details in the files read on demand (`cours.md`, `exercices.md`, `jouets.md`, `couverture.md`).

## Licenses

The skill's code and documentation: MIT (`LICENSE`). KaTeX (MIT), LaTeX.css (MIT), TeXtured (CC0) and the MLModern (LPPL), New
Computer Modern, Latin Modern and TeX Gyre Chorus fonts (GUST Font License) keep theirs: `LICENCES-TIERCES.md`.
