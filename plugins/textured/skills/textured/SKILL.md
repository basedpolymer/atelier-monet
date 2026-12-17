---
name: textured
description: Produit un document, un rapport, une note ou un cours complet en HTML au style LaTeX (gabarit TeXtured) à partir d'une source Markdown, avec formules, molécules, figures interactives et PDF A4. Utiliser quand l'utilisateur demande « avec mon template TeXtured », « en TeXtured », « /textured », ou un rapport ou un cours HTML dans ce style.
---

# TeXtured HTML

Tu écris une **source courte** (Markdown) ; `textured.py` en fait une page HTML complète et autonome. N'écris jamais
le `<head>`, les styles ni les scripts. Ne lis ni `assets/` ni la page produite : le bilan dit tout. Fichiers à lire
seulement quand la demande les appelle : `cours.md` (cours complet, priorités), `exercices.md` (exercices, QCM),
`jouets.md` (figure interactive), `couverture.md` (couverture), `exemple.md` (en cas de doute).

## Marche à suivre

1. Écrire `nom.md` à côté de l'endroit où la page doit vivre (on modifie la source pour mettre à jour).
2. `python3 <skill>/textured.py nom.md --ouvrir` → `nom.html`, ouvert dans le panneau de `vitrine` s'il est installé (sinon le navigateur) ; `<skill>` est le dossier de ce fichier (sous Windows :
   `python`, `python3` n'y étant qu'un raccourci vers le Microsoft Store).
3. Lire la ligne de bilan ; corriger la source et relancer tant qu'il reste une ligne `erreur :` ou `avis :`.

## En-tête de la source

```
---
titre: Titre du document
soustitre: Une phrase (facultatif ; pas avec un chapeau)
surtitre: Rubrique en petites capitales (facultatif)
auteur: Prénom Nom
date: 2026-11-15
description: Une phrase pour les moteurs et les aperçus de lien.
tirage: #00a95c
---
```

**Encre (`tirage:`)** : à choisir à chaque page d'après le sujet, une encre de risographie franche (`#0078bf` bleu,
`#00a95c` vert, `#ff48b0` rose, `#ff6c2f` orange, `#00838a` sarcelle, `#765ba7` violet, `#f15060` rouge, `#bb8b41` or…).
La page en tire ses pastels (lettrine, numéros, surlignages, losanges, jouets). Deux couleurs, `tirage: #d20f39 #e78284` : la seconde vaut en thème sombre. Sans elle, une encre tirée du titre ;
`tirage: non` : page grise.

Facultatif : `lang: en` · `plan: non` (pas de sommaire ;
`plan: pdf` : imprimé aussi, seul sur sa page ; `plan: ligne` : les sections en une ligne de liens sous le titre, sans panneau
latéral, à mettre d'office sur une page courte de trois à neuf sections ; `## Titre long {court="Titre"}` y raccourcit un nom, un ou deux mots de préférence) · `entete: oui` (titre courant et numéro en haut des pages imprimées) · `numeros: non` ·
`densite: compacte` · `lettrine: 3|non` · `court:` (titre courant et onglet) · `pied:` · `prive: oui` (noindex) ·
`avertissement: **Gras.** Texte` (bandeau en haut jusqu'à « J'ai compris ») · `langues: fr=URL, en=URL` ·
`url:`, `image:` (page publiée) · `csp: non`.

**Titre-marque** : à poser d'office sur une page au nom court (un produit, une molécule, un outil, un logiciel) : titre
« Nom : suite » et `marque: guide` (texte de la bande, à choisir : guide, cours, note, fiche… ; `marque: oui` : sans
bande). Le nom s'imprime en grand, en minuscules, doublé à l'encre de la page ; la lettrine s'efface.

**Fond animé** (seulement sur demande) : un bloc `::: fond` avec un seul `<svg viewBox="0 0 200 200">` au trait fin (`stroke="currentColor"`) : le dessin quitte le corps et passe derrière le titre, à l'encre de la page ; il déborde à droite du corps quand l'écran a de la marge, estompé vers ses bords et vers le titre. Un élément de classe `tourne` tourne autour du centre (`style="--duree:90s"` ; `inverse` : dans l'autre sens), `respire` le fait battre, `scintille` le fait pâlir et revenir (`--retard:-3s` pour désynchroniser) ; les cercles d'un groupe `class="noeuds"` se relient au curseur de la souris à son passage ; immobile dans le PDF et pour qui a demandé moins d'animations. Des motifs, pas des illustrations (`couverture.md`).

**Favicon et titre d'onglet** : posés d'office (marque géométrique à l'encre de la page) ; ne les changer que sur
demande (`icone:`, `onglet:`, voir la fin de `couverture.md`). **Couverture** : seulement sur demande ; choisir le
motif par `python3 <skill>/textured.py --motifs "sujet"`, puis `couverture: motif` dans l'en-tête (`couverture.md`) ;
`nu` : motif seul, sans texte ; `corps` (seulement sur demande : par défaut, la couverture est hors du corps de la page, dans la marge) : à côté du titre ; `garde` : page de titre d'un rapport
LaTeX (établissement, lettrine, accroche, mentions), sans motif.

## Écrire le corps

Markdown pandoc. Sections `##`, sous-sections `###`, numérotées par le script (`{-}` : sans numéro ; `{#id}` :
identifiant). Pas de `#` : le titre vient de l'en-tête.

| Besoin | Source |
|---|---|
| Formule | `\(…\)`, `\[…\]` (KaTeX) ; chimie (mhchem) : `\ce{CH4 + 2 O2 -> CO2 + 2 H2O}`, `\ce{A <=> B}`, unités `\pu{-890 kJ mol-1}` ; coefficient littéral entre `$` (`\ce{$(n+1)$ CH2=CHC6H5}`, sinon lu comme une charge) ; équation longue : deux lignes dans `aligned`, la seconde ouverte par `\ce{-> …}` |
| Molécule | `::: molecule Légende. {#fig-id smiles="C=Cc1ccccc1"}` puis `:::` : formule développée numérotée comme une figure (au trait, couleur du texte) ; `surligne="C=C"` : un motif (SMARTS) surligné à l'encre de la page, plusieurs séparés par des espaces, chacun son encre ; dans une ligne ou un tableau : `` `C=CCl`{.smiles} ``. Le bilan donne la formule brute de chaque SMILES : la comparer à l'attendue (un SMILES juste peut dire une autre molécule) |
| Réaction | `::: reaction Légende. {#fig-id smiles="CC(=O)O.OCC>>CC(=O)OCC.O"}` puis `:::` : réactifs, flèche, produits (SMILES de réaction, `réactifs>agents>produits` avec des agents). Pour suivre des atomes, les numéroter des deux côtés (`[CH3:1][C:2](=[O:3])[OH:4]…`) : chaque réactif garde sa couleur dans les produits. Le bilan dit si elle est équilibrée, sinon l'écart par élément. Ni conditions sur la flèche ni noms sous les molécules : les dire dans la légende, ou dessiner un schéma SVG |
| Renvoi | `[](#id)` → « § 2.1 », « figure 3 », « tableau 1 » (jamais de numéro tapé) |
| Phrase clé | `==texte==` : surlignée à l'encre de la page ; une par page ou par grande partie, quelques mots |
| Source citée | `[Thermo 2026, p. 12]{.src}` ; apport extérieur : `[texte]{.hs}` |
| Bibliographie | `biblio: refs.json` dans l'en-tête, `[Hay 2026 ; Bulik 2022, p. 4]{.src}` dans le texte (les clés du fichier), puis `::: bibliographie` et `:::` là où écrire la liste (repliée dans un volet qu'un clic sur une citation ouvre et que l'impression déplie ; `::: bibliographie {ouverte="oui"}` la laisse ouverte) : chaque citation devient un lien (référence complète au survol), chaque entrée renvoie aux passages qui la citent ; une clé absente du fichier donne un avis. Remplir le fichier par DOI : `python3 <skill>/biblio.py refs.json ajouter 10.1038/… --cle "Hay 2026"` (`--groupe`, `--note`, `--marque` ; `verifier` : entrées incomplètes). À poser d'office dès qu'une page cite plus d'une dizaine d'articles |
| Note | `texte[^1]` puis `[^1]: La note.` |
| Tableau | tableau Markdown, puis `: Légende. {#tab-id}` |
| Image | `![Légende](fichier.png){#fig-id}` seule dans son paragraphe (embarquée ; liée si l'adresse part de `/` : `largeurs="800 1200"` y ajoute le srcset de `nom-800.webp`, `nom-1200.webp`) |
| Schéma | `<figure id="fig-id"><svg viewBox="…" role="img" aria-label="…">…</svg><figcaption>Légende.</figcaption></figure>` ; le viewBox serre le dessin, même marge à gauche et à droite (avec `--pdf` ou `--apercu`, un dessin décentré donne un avis) |
| Bloc large | `::: large` … `:::` (grande figure, grand tableau : sans lui, tout reste dans la colonne de texte ; à mettre d'office autour d'un schéma détaillé, d'un jouet à graphique et d'un tableau d'au moins quatre colonnes ou aux cellules longues ; un jouet, un tableau de trois colonnes au plus et un schéma seul y prennent d'eux-mêmes une largeur moyenne) ; `::: paysage` : de même, et sur ses propres pages en paysage dans le PDF |
| Code | bloc ouvert par ```` ```python ```` (`bash`, `javascript`, `html`, `css`, `json`, `latex`… : la langue après les trois accents) : coloré selon la langue, Catppuccin Latte en clair, Frappé en sombre ; sans langue, pas de couleur (sortie de terminal, arborescence) ; dans la ligne : `` `code` `` |
| Bouton | `[Texte](url){.bouton}` (`.bouton .second`) ; `---` : filet à losange |

**Image à partager** : posée d'office sur chaque figure, tableau et jouet ; au survol, trois boutons (lien, copier l'image, télécharger ; au doigt, feuille de partage du téléphone). Le PNG montre le bloc (thème, réglages du jouet) et sa légende (l'explication, pour un jouet), composés comme sur un ordinateur même depuis un téléphone, rien d'autre : une légende doit donc se comprendre sans le texte autour. Une `<figure>` faite de HTML seul (ni image, ni SVG) : `data-image` sur elle. Une figure animée en boucle reçoit en plus un bouton pause ; son image montre l'instant affiché, ou celui de `data-image="14s"` (à donner si la boucle passe par des états incomplets).

Blocs : `::: classe Titre facultatif {attributs}`, contenu, `:::` seul sur sa ligne ; ils s'emboîtent. `chapeau` ·
`def`, `res`, `retenir`, `piege` (cartes) · `remarque`, `exemple`, `methode` (filet gauche) ; un titre qui ne dit que le
genre du bloc (« À retenir », « Piège ») devient une étiquette, un vrai titre reste en gras ·
`demo`, `plus` (repliables) · `cartes` > `carte` · `figures` (côte à côte).

SVG : `stroke="currentColor"`, puis `var(--tirage)`, `--accent`, `--bleu`, `--rouge`, `--vert`, `--orange`, `--violet`,
`--cyan`, `--gris`, `--doux`, `--trait`, `--papier` (ils suivent le thème) ; teintes Catppuccin, Latte en clair et Frappé en sombre : `--ctp-rouge`, `-bordeaux`, `-peche`, `-jaune`, `-vert`, `-sarcelle`, `-ciel`, `-saphir`, `-bleu`, `-lavande`, `-mauve`, `-rose`, `-flamant`, `-rosee` ; jamais de couleur en dur ; `<text>` prend
seul police et couleur (pour le colorer : `style="fill:var(--doux)"`, un attribut `fill` est ignoré). Une forme à remplissage translucide (`fill-opacity`) posée sur des traits les laisse voir : la
doubler dessous d'une forme pleine en `var(--papier)`.

Typographie française posée seule (`lang: fr`) : espace fine insécable avant `: ; ! ?` et dans les guillemets, même
dans le HTML brut ; taper une espace ordinaire.

## Règles de fond

- **Une seule ouverture.** Après le titre : un `chapeau` de trois phrases au plus (le sujet, la réponse, la phrase clé
  surlignée), puis au plus un résumé (panneau `retenir` de six points, tableau de repères ou chiffres clés : un seul
  des trois). Pas de sous-titre avec un chapeau, pas de paragraphe qui annonce le plan (le sommaire le fait) ; mode
  de lecture, sources et repères secondaires dans un bloc `plus`, ou à la fin.
- Prose rédigée, une idée par paragraphe ; encadrés rares. Toute figure a une légende et un texte de remplacement.
- **Exercices, QCM, questions numériques : seulement sur demande** (alors lire `exercices.md`). Sans demande, la
  page explique, démontre et illustre.
- **Rien n'est publié sans demande** (« à partager », « mets-le en ligne ») : si `publier.md` existe dans ce dossier,
  le suivre ; sinon `url:` dans l'en-tête et `--apercu`.

## Options

`--pdf` : `nom.pdf` A4 (Chrome sans interface, ou Edge ; `TEXTURED_NAVIGATEUR=chemin`) ; en regarder une page avant de
le donner (`pdftoppm -r 40 -png -f 1 -l 1 nom.pdf p`). `--apercu` : image de partage 1200 × 630 (`og:image` si `url:`).
`--polices locales` : 100 Ko de moins si Latin Modern est installée. `--assets /chemin` : page légère qui lie l'export
du gabarit (`--exporter DOSSIER`). Source `nom.tx.html` : même en-tête, mêmes classes, en HTML. Un dossier : tout un
cours (`cours.md`). Modifier le gabarit lui-même : `README.md`.
