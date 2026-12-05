# atelier-vitrine

Un panneau à côté de l'agent, dans le terminal. L'agent y affiche ce qui se lit mal en texte : une page de cours
TeXtured avec ses formules et ses molécules, un schéma, un grand tableau, l'aperçu d'un site local, une page web. Il
le fait de lui-même, quand la réponse s'y prête, et garde dans le terminal une réponse courte qui renvoie au panneau.

![Dans Rex : à gauche, l'agent répond en quelques lignes ; à droite, le panneau montre la page TeXtured qu'il a écrite de lui-même, avec ses équations et la molécule de styrène](docs/panneau.webp)

*On demande à l'agent d'expliquer la polymérisation anionique du styrène, sans parler de page ni de panneau : il écrit
la page avec textured et l'ouvre à côté de lui.*

Le panneau est un [terminal-browser](https://terminal-browser.sh) : un vrai navigateur dessiné dans un volet du
terminal (Rex, Ghostty, kitty, WezTerm, iTerm2, tmux…).

## Ce que fait le plugin

- **`vitrine <fichier.html | url | port>`**, une commande que les sessions Claude Code trouvent dans leur `PATH` :
  - un seul panneau par volet d'agent, ouvert à droite la première fois ;
  - un panneau déjà ouvert dans le même onglet sur la même page (ouvert à la main, ou laissé avant la reprise de la
    conversation dans un autre volet) est adopté plutôt que doublé ;
  - une page déjà ouverte y est rechargée (l'agent vient de la réécrire), une autre y prend un onglet ;
  - le curseur reste dans le volet de l'agent ;
  - `vitrine --fermer` ferme le panneau, `vitrine --etat` dit ce que vitrine ferait ici.
- **Un hook de début de session** dit à l'agent ce que vitrine peut montrer d'ici et quand s'en servir. Il ne dit rien
  hors d'un terminal (app de bureau), où il n'y a pas de panneau. Le texte revient après une compaction.
- **Avec [textured](../textured/skills/textured)** : quand il est installé, le hook le recommande pour toute page à écrire
  (explication, cours, note), et `textured.py page.md --ouvrir` ouvre la page dans le panneau.
- **`/tokens [jours]`** (ou `/atelier-vitrine:tokens`) : la consommation de Claude Code en page TeXtured dans le
  panneau, d'après [ccusage](https://ccusage.com) (`bunx ccusage claude daily|session|monthly|blocks --json`) :
  coût par jour sur 14 jours (graphique par famille de modèles et tableau), par modèle (cache lu, cache écrit, entrée,
  sortie), par projet, les dix sessions les plus coûteuses (avec l'identifiant pour `claude --resume`) et le bloc de
  5 h en cours (coût, rythme, projection). Montants au tarif de l'API, tels que ccusage les calcule ; la page dit où
  part la consommation, le pourcentage réel des limites reste dans la barre d'état. La page est écrite dans
  `~/.cache/atelier-vitrine/tokens/` (une seconde commande la recharge) ; la télémétrie de ccusage est coupée
  (`CCUSAGE_TELEMETRY_DISABLED=1`). Il faut bun (ou, à défaut, npx), python3 et textured.
  Autres machines : `VITRINE_TOKENS_HOTES="hote1 hote2"` (hôtes ssh joignables sans mot de passe, bun installé
  là-bas ; shell Unix ou PowerShell) ajoute leurs sessions, avec la part de chaque machine. Couverture sur mesure :
  `VITRINE_TOKENS_COUVERTURE=jetons` (par défaut), `cache`, `fenetre`, `flux` ou `non`.

## Sans panneau

terminal-browser n'existe que pour macOS et Linux. Ailleurs, vitrine se replie :

- **dans un volet [Rex](https://www.superlogical.com/rex) d'une autre machine** (un PC Windows de calcul, par
  exemple) : `rex open` ouvre la page dans le navigateur de l'ordinateur où tourne l'app Rex, celui devant lequel on
  est ; un fichier y est copié, un port local y est relayé ;
- **sinon** : le navigateur de la machine.

Sous Windows, `vitrine.cmd` fait ce repli pour cmd, PowerShell et Python (`textured.py --ouvrir`) ; Git Bash prend
le script `vitrine`.

## Installation

Dans une session Claude Code :

```
/plugin marketplace add basedpolymer/atelier-monet
/plugin install atelier-vitrine@monet
```

Puis terminal-browser, sur chaque Mac ou Linux où l'on veut le panneau :

```
curl -fsSL https://terminal-browser.sh/install | sh
terminal-browser setup
```

Dépendances de `vitrine` : bash et python3 (pour écrire l'adresse d'un fichier).

## Réglages

- `VITRINE_TAILLE` : part du volet que prend le panneau, de 0.2 à 0.95 (0.45 par défaut).
- `VITRINE_COTE` : `right` (par défaut), `down`, `left` ou `up`.

## Licence

MIT (`LICENSE`).
