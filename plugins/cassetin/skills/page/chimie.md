# Chimie : équations, molécules, réactions

À lire dès qu'une page contient une formule chimique.

| Besoin | Source |
|---|---|
| Équation (mhchem) | `\ce{CH4 + 2 O2 -> CO2 + 2 H2O}`, `\ce{A <=> B}`, unités `\pu{-890 kJ mol-1}` ; coefficient littéral entre `$` (`\ce{$(n+1)$ CH2=CHC6H5}`, sinon lu comme une charge) ; équation longue : deux lignes dans `aligned`, la seconde ouverte par `\ce{-> …}` |
| Molécule | `::: molecule Légende. {#fig-id smiles="C=Cc1ccccc1"}` puis `:::` : formule développée numérotée comme une figure (au trait, couleur du texte) ; `surligne="C=C"` : un motif (SMARTS) surligné à l'encre de la page, plusieurs séparés par des espaces, chacun son encre ; dans une ligne ou un tableau : `` `C=CCl`{.smiles} ``. Le bilan donne la formule brute de chaque SMILES : la comparer à l'attendue (un SMILES juste peut dire une autre molécule) |
| Réaction | `::: reaction Légende. {#fig-id smiles="CC(=O)O.OCC>>CC(=O)OCC.O"}` puis `:::` : réactifs, flèche, produits (SMILES de réaction, `réactifs>agents>produits` avec des agents). Pour suivre des atomes, les numéroter des deux côtés (`[CH3:1][C:2](=[O:3])[OH:4]…`) : chaque réactif garde sa couleur dans les produits. Le bilan dit si elle est équilibrée, sinon l'écart par élément. Ni conditions sur la flèche ni noms sous les molécules : les dire dans la légende, ou dessiner un schéma SVG |
