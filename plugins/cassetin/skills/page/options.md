# Options rares

À lire quand l'utilisateur demande un réglage absent de `SKILL.md`.

## En-tête

- **Sommaire** : `plan: pdf` (imprimé aussi, seul sur sa page).
- **Impression** : `entete: oui` (titre courant et numéro en haut des pages) ; bloc `::: paysage` (ses propres pages en paysage).
- **Titre** : `surtitre: Rubrique` (petites capitales au-dessus du titre, seulement sur demande), `lettrine: 3|non`, `court:`
  (titre courant et onglet), `onglet:`, `icone:` (`couverture.md`).
- **Page écrite par une IA** : `ia:` met un losange devant l'auteur, et un colophon à la fin de la page ; valeurs :
  `oui`, `sous-agents`, `relu` (par un humain, en entier), `verifie` (par une seconde IA), `duo` (humain et IA), `main` (sans IA).
  `ia-detail:` ajoute au colophon une phrase courte, propre à la page, qui ne redit ni l'auteur ni la relecture (« | » entre deux). Les chapitres d'un cours en héritent.
- **Corps** : `numeros: non`, `densite: compacte`.
- **Encre** : deux couleurs, `tirage: #d20f39 #e78284` (la seconde vaut en thème sombre) ; `tirage: non` (page grise) ; sans la
  ligne, une encre tirée du titre.
- **Autour** : `pied:` · `avertissement: **Gras.** Texte` (bandeau en haut jusqu'à « J'ai compris »).
- **Page publiée** : `url:`, `image:`, `langues: fr=URL, en=URL`, `prive: oui` (noindex), `csp: non`.

## Fond animé

**Fond animé** (seulement sur demande) : un bloc `::: fond` avec un seul `<svg viewBox="0 0 200 200">` au trait fin (`stroke="currentColor"`) : le dessin quitte le corps et passe derrière le titre, à l'encre de la page ; il déborde à droite du corps quand l'écran a de la marge, estompé vers ses bords et vers le titre. Un élément de classe `tourne` tourne autour du centre (`style="--duree:90s"` ; `inverse` : dans l'autre sens), `respire` le fait battre, `scintille` le fait pâlir et revenir (`--retard:-3s` pour désynchroniser) ; les cercles d'un groupe `class="noeuds"` se relient au curseur de la souris à son passage ; immobile dans le PDF et pour qui a demandé moins d'animations. Des motifs, pas des illustrations (`couverture.md`).

## Image à partager

**Image à partager** : posée d'office sur chaque figure, tableau et jouet ; au survol, trois boutons (lien, copier l'image, télécharger ; au doigt, feuille de partage du téléphone). Le PNG montre le bloc (thème, réglages du jouet) et sa légende (l'explication, pour un jouet), composés comme sur un ordinateur même depuis un téléphone, rien d'autre : une légende doit donc se comprendre sans le texte autour. Une `<figure>` faite de HTML seul (ni image, ni SVG) : `data-image` sur elle. Une figure animée en boucle reçoit en plus un bouton pause ; son image montre l'instant affiché, ou celui de `data-image="14s"` (à donner si la boucle passe par des états incomplets).

## Images d'un site

Adresse qui part de `/` : l'image est liée, pas embarquée ; `largeurs="800 1200"` (avec `width` et `height`) y ajoute le srcset de
`nom-800.webp` et `nom-1200.webp`.

## Extrait d'une source

`::: source {de="02-cone.md#identifiant"}` puis `:::` : le passage qui porte cet identifiant (bloc, section, figure, tableau), tiré du
fichier à chaque construction, en bloc de code. Pour montrer une source sans la recopier.

## Ligne de commande

- `--polices locales` : 100 Ko de moins si New Computer Modern et Latin Modern sont installées.
- `--assets /chemin` : page légère qui lie l'export du gabarit (`--exporter DOSSIER`).
- `CASSETIN_NAVIGATEUR=chemin` : le navigateur de `--pdf` et `--apercu`.
- Source `nom.tx.html` : même en-tête, mêmes classes, en HTML.
