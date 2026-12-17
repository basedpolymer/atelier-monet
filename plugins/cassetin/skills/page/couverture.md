# Couverture, favicon et titre d'onglet

**Couverture : seulement sur demande** (« avec une couverture »). Favicon et titre d'onglet : posés d'office sur toute
page, à ne changer que sur demande. **Des motifs, pas des illustrations** : champs de points, grilles, faisceaux,
arcs, trames. Le sujet n'en donne que la structure, jamais un objet dessiné, un schéma, un pictogramme ni du texte.

## Poser

Une ligne d'en-tête, chaque mot facultatif : `couverture: motif teinte place nombre corps`.

```
court: Démixtion
couverture: binodale encre bas
```

- **motif** : choisir par `python3 <skill>/cassetin.py --motifs "sujet"` (classement, un motif par ligne) ; `oui` le
  tire de l'en-tête. `--planche [domaine]` écrit `nom.couvertures.html`, le document dans chaque motif, pour l'utilisateur.
- **teinte** : `claire` (pastel), `encre` (aplat), `sombre` (nuit teintée). En `claire` et `sombre`, l'accent prend
  une teinte presque opposée à l'encre ; un motif en traits passe en dégradé, un motif en formes pleines alterne
  quatre encres (traitement déclaré par motif dans `COULEUR`, `couverture.py`) ; un mot le force : `multi`, `uni`,
  `degrade`, `horizontal`, `vertical`, `diagonal`, `radial` ; `mono` : une encre. `encre` : une.
- **place** : `garde` (page de titre de rapport, ci-dessous) · `haut` (titre, illustration cadrée, fiche) · `bas` (illustration puis titre au tiers bas) · `plein`
  (illustration à fond perdu) · `fond` (motif sur toute la couverture, titre en cartouche) · `nu` (le motif seul sur
  toute la couverture : ni titre, ni fiche, ni pied ; une texture la couvre à fond perdu, un schéma y est centré).
- **nombre** : un autre tirage du même motif (`couverture: reseau 2`). Même titre, même couverture.
- **corps** (seulement sur demande ; par défaut, la couverture est hors du corps de la page) : la couverture reste dans la colonne du texte, en haut à droite à côté du titre, à toutes les largeurs ;
  sans ce mot, elle passe dans la marge de droite sur grand écran. Sur un téléphone, il n'y en a pas ;
  sommaire ouvert sur très grand écran, dans la colonne libre à droite ; sur papier, en page de garde dans tous les cas.

Motif seul (article de site) : `couverture: anneaux sombre nu`, dans la marge ; un dessin sur mesure sans texte se fait
en couverture entière (bloc ci-dessous en 200 × 300, sans `<text>`), avec `couverture: sombre`. `corps` ne s'ajoute que
si l'utilisateur veut la couverture à côté du titre.

Le titre de la couverture est `court:`, sinon `titre:`, en capitales : **un ou deux mots**. `soustitre:` court,
`surtitre:`, `auteur:` et l'année y figurent ; l'encre est celle de la page.

## Page de garde

`couverture: garde` : la page de titre d'un rapport au gabarit LaTeX TeXtured, sans motif, sur papier blanc, en pleine
page A4 dans le PDF (le titre n'est alors pas répété en tête de la page suivante) et en vignette à l'écran. Clés lues :

```
etablissement: Université de Lisière · Master de chimie | UE 4C210 · Génie des procédés | Projet 2026-2027
accroche: Quelles barrières pour une colonne d'absorption en marche dégradée ?
mentions: Encadrants : A. Martin, B. Durand | Rapport remis le *date à compléter*
lettrine: R
```

`etablissement:` (lignes séparées par « | », sinon le surtitre) en haut sur un filet ; `titre:` et `soustitre:` ;
`accroche:` en italique sur un filet de l'encre ; en bas `auteur:`, puis `mentions:` (« | » entre les lignes, `*…*` en
italique) et la date. `lettrine:` : la lettre pâle derrière le titre (par défaut, la première du premier mot du titre,
article sauté ; elle sert aussi au titre de la page). Avec `plan: pdf` et `entete: oui`, le PDF suit le rapport
LaTeX : garde, sommaire, pages à titre courant.

## Catalogue

213 motifs, rangés par domaine : formes générales, le document lui-même, polymères, mécanique, procédés et réacteurs,
calcul et optimisation, risques, physique et astronomie, Terre et climat, mathématiques, chimie, vivant, médecine,
informatique et IA, ingénierie, sciences humaines, psychologie et psychiatrie, alimentation, nutrition et pharmacologie,
arts, musique, jeux et sport. `--motifs "sujet"` donne les mieux placés avec leur dessin, à défaut les domaines ;
`--motifs "domaine"`, les motifs de ce domaine ; `--motifs` seul, tout le catalogue (long).

## Dessin sur mesure

Quand aucun motif ne dit le sujet : un bloc `::: couverture` (retiré du corps) avec **un seul SVG**, sans ligne vide.
`viewBox="0 0 200 200"` remplace l'illustration ; `viewBox="0 0 200 300"` fait **la couverture entière**, ses textes
reprenant `{TITRE}`, `{titre}`, `{soustitre}`, `{surtitre}`, `{auteur}`, `{annee}`, `{mots}`. Couleurs :
`currentColor`, `var(--ca)` (accent, une ou deux touches), `var(--cd)` (trait doux), `var(--cf)` (fond) ; rien
d'autre. Trouver la structure du sujet (partage, progression, convergence, répétition, amortissement), la traduire en
points, grille, faisceau ou trame, à 8 unités du bord, traits de 1 à 3 unités.

```
::: couverture
<svg viewBox="0 0 200 200">
<path d="M20 20h0M50 20h0M80 20h0M110 20h0M140 20h0M170 20h0M20 50h0M50 50h0M80 50h0M110 50h0" stroke="currentColor" stroke-width="3" stroke-linecap="round"/>
<path d="M140 50h0M170 50h0M50 80h0M80 80h0M110 80h0M140 80h0M80 110h0M110 110h0" stroke="currentColor" stroke-width="7" stroke-linecap="round"/>
<path d="M170 80h0M110 140h0M140 140h0M140 170h0" stroke="currentColor" stroke-width="13" stroke-linecap="round"/>
<circle cx="170" cy="170" r="12" fill="var(--ca)"/>
</svg>
:::
```

Couverture entière : même bloc en `viewBox="0 0 200 300"`, avec un fond `<rect width="200" height="300"
fill="var(--cf)"/>`, puis `<text x="16" y="250" font-size="24">{TITRE}</text>` (24 tient une dizaine de capitales ;
`font-weight="400"` allège, `style="font-family: var(--texte)"` passe en romain).

## Favicon et titre d'onglet

Par défaut : la marque géométrique du motif de la couverture, sinon celle du sujet, à l'encre de la page ; un cours
porte le favicon de son accueil. Sur demande :

- `icone: nom` : une marque (`losange`, `anneau`, `anneaux`, `arc`, `onde`, `ondes`, `points`, `grille`, `damier`,
  `barres`, `triangle`, `quarts`, `etoile`, `disques`, `demi`, `escalier`, `eventail`, `sablier`, `hexagone`, `carre`,
  `chevrons`, `spirale`, `tirets`, `croix`, `lune`, `tresillo`, `ruche`, `serge`, `rappel`, `lobes`, `recul`, `tolerance`,
  `habituation`, `pic`, `dents`, `coude`, `caille`, `survivants`…) ou un nom de motif ; `lettre` (ou `lettre Ω`) ; une
  adresse ; `non`. À la suite, une teinte (`claire|encre|sombre`), une forme (`carre|rond|nu`) ou une encre :
  `icone: anneau sombre rond`. `--icones` montre toutes les marques.
- Bloc `::: icone` : un `<svg viewBox="0 0 32 32">`, deux ou trois formes, mêmes couleurs que la couverture.
- `onglet: texte` remplace le titre d'onglet (par défaut : `court:` ou le titre ; « Chapitre 2 · Titre court — Cours »
  pour un chapitre).
