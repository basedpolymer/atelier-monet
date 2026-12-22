---
name: page
description: Produit un document, un rapport, une note ou un cours complet en HTML au style LaTeX (gabarit cassetin) à partir d'une source Markdown, avec formules, molécules, figures interactives et PDF A4. Utiliser quand l'utilisateur demande « en cassetin », « /cassetin », « avec mon template », ou un rapport ou un cours HTML dans ce style.
---

# cassetin

Tu écris une **source courte** (Markdown) ; `cassetin.py` en fait une page HTML complète et autonome. N'écris jamais le
`<head>`, les styles ni les scripts. Ne lis ni `assets/` ni la page produite : le bilan dit tout.

Fiches à lire **seulement** quand la demande les appelle : `chimie.md` (équations chimiques, molécules) · `biblio.md` (plus de dix
articles cités) · `jouets.md` (figure interactive) · `cours.md` (plusieurs chapitres) · `exercices.md` (exercices, QCM) ·
`couverture.md` (couverture, favicon) · `options.md` (tout autre réglage) · `exemple.md` (tous les blocs, en cas de doute).

## Marche à suivre

1. Écrire `nom.md` là où la page doit vivre (on modifie la source pour mettre à jour).
2. `python3 <skill>/cassetin.py nom.md --ouvrir` (`<skill>` : le dossier de ce fichier ; sous Windows, `python`). `--pdf` : aussi
   un A4, dont on regarde une page avant de le donner (`pdftoppm -r 40 -png -f 1 -l 1 nom.pdf p`).
3. Lire le bilan ; corriger la source et relancer tant qu'il reste une ligne `erreur :` ou `avis :`.

## En-tête

```
---
titre: Titre du document
auteur: Claude Opus 5.6
ia: oui
date: 2026-11-15
description: Une phrase pour les moteurs et les aperçus de lien.
tirage: #00a95c
---
```

- `tirage:` : l'encre de la page, choisie d'après le sujet (`#0078bf` bleu, `#00a95c` vert, `#ff48b0` rose, `#ff6c2f` orange,
  `#00838a` sarcelle, `#765ba7` violet, `#f15060` rouge, `#bb8b41` or…).
- `ia: oui` : d'office quand tu écris la page, avec ton nom de modèle dans `auteur:` (« Claude Opus 5.6 ») ; la page le dit
  sous le titre et dans un colophon. `duo` si l'utilisateur a écrit une part du texte ; autres valeurs : `options.md`.
- `plan: ligne` : d'office sur une page de trois à neuf sections (une ligne de liens sous le titre ; `## Titre long {court="Titre"}`
  y raccourcit un nom). Plus longue : rien, le sommaire est latéral. `plan: non` : aucun.
- `marque: guide` : d'office sur un nom court (produit, molécule, logiciel), avec un titre « Nom : suite » ; le texte de la bande est
  à choisir (guide, cours, note, fiche).
- `soustitre:` : une phrase, jamais avec un chapeau. `lang: en` : page en anglais.
- Pas de surtitre, de couverture ni de fond animé sans demande.

## Corps

Markdown pandoc. Sections `##`, sous-sections `###`, numérotées par le script (`{-}` : sans numéro ; `{#id}` : identifiant) ;
pas de `#`. `### Titre {.repli}` : sous-section repliée sous son titre (méthode, annexe longue).

| Besoin | Source |
|---|---|
| Formule | `\(…\)`, `\[…\]` (KaTeX) |
| Renvoi | `[](#id)` → « § 2.1 », « figure 3 », « tableau 1 » (jamais de numéro tapé) |
| Phrase clé | `==texte==` : une par page ou par grande partie, quelques mots |
| Source citée | `[Thermo 2026, p. 12]{.src}` ; apport extérieur : `[texte]{.hs}` ; note : `texte[^1]` puis `[^1]: La note.` |
| Tableau | tableau Markdown, puis `: Légende. {#tab-id}` ; `.triable` dès une dizaine de lignes comparables |
| Graphique | `::: graphique {unite="milliers"}`, un tableau Markdown (noms, puis une colonne par série), `: Légende. {#fig-id}`, `:::` → barres ; `type="courbes"` ; facultatifs : `repere="1 : population générale"`, `couleurs="orange bleu"` (par série, ou par ligne s'il n'y en a qu'une). Jamais de barres en SVG à la main |
| Image | `![Légende](fichier.png){#fig-id}` seule dans son paragraphe ; une **photo** : `{#fig-id .cadre}` |
| Schéma | `<figure id="fig-id"><svg viewBox="…" role="img" aria-label="…">…</svg><figcaption>Légende.</figcaption></figure>`, viewBox serrée sur le dessin |
| Bloc large | `::: large` … `:::` autour d'un schéma détaillé, d'un jouet à graphique, d'un tableau d'au moins quatre colonnes |
| Chiffres clés | `::: chiffres`, une liste `- **2 162 kcal** par jour`, `:::` (deux à six) |
| Verdict | `[OUI]{.tampon .oui}` (`.non`, `.mi`, ou `.tampon` seul) : un ou deux mots, dans un tableau qui compare |
| Code | bloc ouvert par ```` ```python ```` (coloré selon la langue) ; dans la ligne : `` `code` `` |
| Bouton | `[Texte](url){.bouton}` (`.bouton .second`) ; `---` : filet à losange |

Blocs : `::: classe Titre facultatif`, contenu, `:::` seul sur sa ligne ; ils s'emboîtent. `chapeau` · `def`, `res`, `retenir`,
`piege` (cartes) · `remarque`, `exemple`, `methode` (filet à gauche) · `demo`, `plus` (repliables) · `cartes` > `carte` · `figures`
(côte à côte).

SVG : `stroke="currentColor"`, puis `var(--tirage)`, `--bleu`, `--rouge`, `--vert`, `--orange`, `--violet`, `--cyan`, `--gris`,
`--doux`, `--trait`, `--papier` : ils suivent le thème, jamais de couleur en dur. `<text>` prend seul police et couleur (la
changer : `style="fill:var(--doux)"`). Sous une forme translucide posée sur des traits, une forme pleine en `var(--papier)`. Flèche
en pointillés : sa pointe dans un tracé à part, plein.

Espaces fines françaises posées seules : taper une espace ordinaire.

## Règles de fond

- **Une seule ouverture.** Un `chapeau` de trois phrases au plus (le sujet, la réponse, la phrase clé surlignée), puis au plus un
  résumé (`retenir` de six points, tableau de repères ou `chiffres` : un seul des trois). Pas de paragraphe qui annonce le plan ;
  sources et mode de lecture à la fin ou dans un bloc `plus`.
- `avis : étiquette …` : un texte de schéma est coupé, superposé ou barré ; le déplacer. `schémas : non contrôlés` : pas de
  navigateur ici, regarder la page.
- Prose rédigée, une idée par paragraphe ; encadrés rares. Toute figure a un texte de remplacement et une légende qui se comprend
  seule : elle part avec l'image que le lecteur peut copier.
- **Exercices et QCM : seulement sur demande.** Sans elle, la page explique, démontre et illustre.
- **Rien n'est publié sans demande** : suivre alors la recette du site (son `CLAUDE.md`, ou `publier.md` dans ce dossier) ; sans
  recette, `url:` dans l'en-tête et `--apercu`.
- Modifier le gabarit lui-même : `README.md`.
