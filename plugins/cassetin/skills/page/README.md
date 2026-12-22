# cassetin

*English: [README.en.md](README.en.md) · Exemple en ligne : [basedpolymer.eu/cassetin](https://basedpolymer.eu/cassetin)*

Skill Claude Code : une source Markdown courte devient une page HTML autonome au style d'un document LaTeX
(MLModern, filets à losanges, tableaux booktabs, encadrés en cartes de papier posées, titre-marque, formules KaTeX pré-rendues, thème clair et sombre), ou un cours
complet : chapitres reliés, jouets interactifs, priorités de révision. Une option en tire un PDF A4, une autre l'image
de partage ; une couverture se dessine sur demande.

![Une page cassetin en clair, avec sa couverture](../../../../docs/cassetin/document.jpg)

![La même page en sombre](../../../../docs/cassetin/sombre.jpg)

Chaque page a son encre, choisie par Claude d'après le sujet ; la page en tire ses pastels :

![Une page dans six encres](../../../../docs/cassetin/encres.jpg)

Un cours : encadré des priorités en tête de chapitre, jouets interactifs qui suivent l'encre et le thème.

![Chapitre d'un cours, avec son encadré de priorités](../../../../docs/cassetin/cours.jpg)

![Un jouet : curseurs et courbe](../../../../docs/cassetin/jouet.jpg)

Couvertures génératives, et PDF A4 :

![Planche des couvertures d'un même document](../../../../docs/cassetin/couvertures.jpg)

![Trois pages du PDF](../../../../docs/cassetin/pdf.jpg)

Adaptation HTML du gabarit LaTeX [TeXtured](https://github.com/jdujava/TeXtured) de Jonáš Dujava, sans lien avec son
auteur.

## Installer

Dépendances : Python 3.10 ou plus, [pandoc](https://pandoc.org), [bun](https://bun.sh) ou [node](https://nodejs.org) (bun s'il est là) ; pour `--pdf` et
`--apercu`, Google Chrome, à défaut Microsoft Edge (présent sous Windows). macOS : `brew install pandoc node` ;
Windows : `winget install JohnMacFarlane.Pandoc OpenJS.NodeJS.LTS`.

En plugin, dans une session Claude Code :

```
/plugin marketplace add basedpolymer/atelier-monet
/plugin install cassetin@monet
```

Ou à la main, en skill personnel (macOS, Linux) :

```bash
git clone https://github.com/basedpolymer/atelier-monet.git
ln -s "$PWD/atelier-monet/plugins/cassetin/skills/page" ~/.claude/skills/cassetin
```

Sous Windows, copier le dossier `plugins/cassetin/skills/page` dans `%USERPROFILE%\.claude\skills\cassetin`.
Ensuite, demander à Claude « un rapport en cassetin sur … », « un cours complet en cassetin sur … », ou `/cassetin:page`.

## Utiliser à la main

```bash
python3 cassetin.py doc.md --ouvrir      # doc.html, ouvert dans le navigateur ou le panneau de vitrine (Windows : python)
python3 cassetin.py doc.md --pdf         # et doc.pdf (A4)
python3 cassetin.py doc.md --apercu      # et doc.preview.jpg (1200 × 630, og:image)
python3 cassetin.py cours/               # un cours entier : index.md et ses chapitres
python3 cassetin.py doc.md --couverture  # avec une couverture (couverture.md)
python3 cassetin.py doc.md --planche     # doc.couvertures.html : la couverture dans chaque motif
python3 cassetin.py --exporter DOSSIER   # styles et polices pour un site (mode --assets), KaTeX en fichiers à part
```

`CASSETIN_NAVIGATEUR=/chemin/vers/chrome` impose le navigateur de `--pdf` et `--apercu`. Exemples : `exemple.md` (tous
les composants), `exemples/cours/` (un cours de deux chapitres et deux jouets).

## Partager une figure

Au survol d'une figure, d'un tableau ou d'un jouet (toujours visibles sur un écran tactile) : copier le lien, copier
l'image, la télécharger ou l'envoyer par la feuille de partage du téléphone. Le PNG (environ 1 600 px de large) se fabrique
dans la page, sans serveur ni bibliothèque : le bloc dans le thème affiché et sa légende, composés comme sur un ordinateur,
même depuis un téléphone. Une figure animée en boucle a aussi un bouton pause ; son image montre l'instant affiché. L'icône du bouton se change en coche quand c'est fait. Par script : `await cassetin.image(élément)` rend le PNG.

## Personnaliser

Où et comment publier une « version à partager » (site, traduction…) se dit dans le `CLAUDE.md` du site, que Claude lit quand il
y travaille ; ou dans un `publier.md` posé dans le dossier du skill, si le skill est installé à la main (git l'ignore, et un plugin
ne l'emporte pas).

## Modifier le gabarit

- `cassetin.py` : assemblage et contrôle ; `biblio.py` : bibliographie (fichier JSON de références aux champs de CSL, rempli par DOI
  auprès de Crossref ; citations liées, liste des références) ; `couverture.py` : couvertures (palette, mise en page, planche) ;
  `motifs.py` : motifs et catalogue par domaine ; `graphique.py` : tableau → graphique SVG (`::: graphique`) ; `icone.py` : marques des favicons ; `polices.py` (fontTools) : coupe
  chaque police en une base (latin-1, ponctuation du français) et un complément chargé à la demande
  (`unicode-range`), et réécrit le bloc `polices` de `cassetin.css`.
- `assets/cassetin.css`, `assets/couverture.css`, `assets/cassetin.js` : découpés en blocs `/*@ nom | motif */` ; un bloc
  n'est embarqué que si son motif apparaît dans la page.
- `assets/rendu-math.cjs` (KaTeX et son extension mhchem) et `assets/rendu-smiles.cjs` (RDKit.js, 7,6 Mo téléchargés
  au premier usage dans `~/.cache/cassetin` et vérifiés par leur empreinte) rendent formules, molécules et réactions à la construction, par bun ou node : la page n'a besoin d'aucun script pour
  les afficher, ni le PDF.
- Après un changement : `python3 tests/verifier.py --pdf` (construit l'exemple, le cours d'exemple et une couverture,
  exige des bilans propres et des jouets sans erreur ; tourne aussi sur GitHub), puis regarder les pages en clair, en
  sombre, à largeur de téléphone et sur papier.
- `SKILL.md` est lu par Claude à chaque usage : le garder court ; le détail va dans les fichiers lus à la demande
  (`chimie.md`, `biblio.md`, `options.md`, `cours.md`, `exercices.md`, `jouets.md`, `couverture.md`).

## Licences

Code et documentation du skill : MIT (`LICENSE`). KaTeX et mhchem (MIT, Apache 2.0), LaTeX.css (MIT), TeXtured (CC0) et les polices MLModern (LPPL), New Computer Modern, Latin Modern et TeX Gyre Chorus (GUST Font License) gardent
les leurs : `LICENCES-TIERCES.md`.
