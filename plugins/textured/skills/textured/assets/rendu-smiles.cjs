// Dessine des molécules et des réactions à partir de leur SMILES, hors navigateur (bun ou node), avec RDKit.js.
// Appel : rendu-smiles.cjs DOSSIER, où DOSSIER contient RDKit_minimal.js et RDKit_minimal.wasm (textured.py les y
// télécharge au premier usage). Entrée (stdin) : JSON [{s: SMILES, r: réaction ?, h: [SMARTS à surligner]}, …].
// Sortie : JSON [{s: svg, l: largeur, h: hauteur, f: formule brute} | {e: erreur}, …] ; une réaction rend en plus
// g et d (formules brutes des réactifs et des produits) et q (écart du bilan atomique, vide si elle est équilibrée).
// Le dessin est au trait, à la couleur du texte (currentColor) ; un surlignage prend une encre du thème.
'use strict';
const path = require('path');

const DOSSIER = process.argv[2];
// encres des surlignages, dans l'ordre : le premier motif (ou le premier réactif) prend l'encre de la page
const ENCRES = ['--tirage', '--bleu', '--orange', '--vert', '--violet', '--rouge', '--cyan'];
// couleurs témoins données à RDKit pour les surlignages d'une molécule, retrouvées ensuite dans le SVG
const temoin = k => [250 / 255, 0, (k + 1) / 255];
const hex = k => '#FA00' + (k + 1).toString(16).padStart(2, '0').toUpperCase();
// une liaison fait 30 unités et une lettre d'atome 13 : à l'échelle que pose textured.py, la lettre a la taille du texte
const DESSIN = { width: -1, height: -1, fixedBondLength: 30, fixedFontSize: 13, bondLineWidth: 1.3, clearBackground: false,
                 padding: 0.03, highlightBondWidthMultiplier: 16, highlightRadius: 0.36 };

const SYMBOLES = ('H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr Rb Sr Y ' +
  'Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf Ta W Re Os Ir Pt Au ' +
  'Hg Tl Pb Bi Po At Rn').split(' ');

// atomes d'une molécule RDKit, par élément (hydrogènes implicites comptés), et charge totale
function compter(mol) {
  const j = JSON.parse(mol.get_json());
  const def = Object.assign({ z: 6, impHs: 0, chg: 0 }, (j.defaults || {}).atom);
  const n = {};
  let charge = 0;
  for (const m of j.molecules) for (const a of m.atoms) {
    const z = a.z ?? def.z, h = a.impHs ?? def.impHs;
    const el = z > 0 ? SYMBOLES[z - 1] || `Z${z}` : '*';
    n[el] = (n[el] || 0) + 1;
    if (h) n.H = (n.H || 0) + h;
    charge += a.chg ?? def.chg;
  }
  return { n, charge };
}

// formule brute dans l'ordre de Hill : C, H, puis l'alphabet (tout dans l'alphabet sans carbone)
function formule({ n, charge }) {
  const cles = Object.keys(n).sort();
  const ordre = n.C ? ['C', ...(n.H ? ['H'] : []), ...cles.filter(k => k !== 'C' && k !== 'H')] : cles;
  const c = Math.abs(charge);
  return ordre.map(k => k + (n[k] > 1 ? n[k] : '')).join('') + (charge ? (c > 1 ? c : '') + (charge > 0 ? '+' : '-') : '');
}

// SVG de RDKit → SVG nu : attributs de présentation au lieu de style="", tout à currentColor, les surlignages (les
// couleurs des ellipses posées sous les atomes) regroupés par encre sous une même opacité, pour un aplat uniforme
function nettoyer(svg, encreDe) {
  const vb = (svg.match(/viewBox='([^']+)'/) || [0, '0 0 0 0'])[1].split(/\s+/).map(Number);
  const corps = svg.slice(svg.indexOf('<!-- END OF HEADER -->') + 22).replace(/<\/svg>\s*$/, '');
  const elements = [...corps.matchAll(/<(path|ellipse|rect|circle|polygon|line)\b([^>]*?)\/?>/g)].map(m => {
    const a = {};
    for (const x of m[2].matchAll(/([\w:-]+)='([^']*)'/g)) a[x[1]] = x[2];
    const st = {};
    for (const x of (a.style || '').split(';')) { const i = x.indexOf(':'); if (i > 0) st[x.slice(0, i).trim()] = x.slice(i + 1).trim(); }
    // les lettres des atomes portent leur couleur en attribut, les traits dans style=""
    for (const k of ['fill', 'stroke']) if (a[k]) { st[k] = st[k] || a[k]; delete a[k]; }
    delete a.style; delete a.class;
    return { balise: m[1], a, st };
  });
  const surligne = [...new Set(elements.filter(e => e.balise === 'ellipse').map(e => e.st.fill))].filter(c => c && c !== 'none');
  const groupes = new Map(surligne.map(c => [c, []]));
  const traits = [];
  const attrs = o => Object.entries(o).map(([k, v]) => ` ${k}="${v}"`).join('');
  for (const { balise, a, st } of elements) {
    const c = surligne.includes(st.fill) ? st.fill : surligne.includes(st.stroke) ? st.stroke : null;
    const largeur = parseFloat(st['stroke-width'] || '0');
    if (c) {
      // aplat : sa couleur vient du groupe ; un trait de liaison surligné garde son épaisseur
      const o = { ...a };
      if (st.fill === 'none') o.fill = 'none'; else if (!largeur) o.stroke = 'none';
      if (largeur) o['stroke-width'] = largeur;
      if (st.fill === 'none') o['stroke-linecap'] = 'round';
      groupes.get(c).push(`<${balise}${attrs(o)}/>`);
      continue;
    }
    const o = { ...a };
    if (st.fill === 'none' || !st.fill) o.fill = 'none';
    if (st.stroke && st.stroke !== 'none' && largeur) { o.stroke = 'currentColor'; o['stroke-width'] = largeur; }
    if (st['stroke-dasharray'] && st['stroke-dasharray'] !== 'none') o['stroke-dasharray'] = st['stroke-dasharray'];
    if (st['stroke-linecap'] && st['stroke-linecap'] !== 'butt') o['stroke-linecap'] = st['stroke-linecap'];
    traits.push(`<${balise}${attrs(o)}/>`);
  }
  const aplats = [...groupes].map(([c, els], i) => {
    const encre = `var(${encreDe ? encreDe(c, i) : ENCRES[i % ENCRES.length]})`;
    return `<g class="mol-sur" fill="${encre}" stroke="${encre}" opacity=".36">${els.join('')}</g>`;
  });
  return {
    s: `<svg viewBox="0 0 ${vb[2]} ${vb[3]}">${aplats.join('')}<g fill="currentColor" stroke-linejoin="round">${traits.join('')}</g></svg>`,
    l: vb[2], h: vb[3],
  };
}

function molecule(R, smiles, motifs) {
  const mol = R.get_mol(smiles);
  if (!mol) return { e: 'SMILES invalide' };
  try {
    const o = { ...DESSIN };
    const at = {}, li = {};
    for (const [k, smarts] of (motifs || []).entries()) {
      const q = R.get_qmol(smarts);
      if (!q) return { e: `motif à surligner invalide (SMARTS) : ${smarts}` };
      const touches = JSON.parse(mol.get_substruct_matches(q));
      q.delete();
      const liste = Array.isArray(touches) ? touches : [touches];
      if (!liste.length || !liste[0].atoms) return { e: `motif à surligner absent de la molécule : ${smarts}` };
      for (const t of liste) {
        for (const i of t.atoms) at[i] = temoin(k);
        for (const i of t.bonds || []) li[i] = temoin(k);
      }
    }
    if (Object.keys(at).length) {
      Object.assign(o, { atoms: Object.keys(at).map(Number), bonds: Object.keys(li).map(Number),
                         highlightAtomColors: at, highlightBondColors: li });
    }
    const rang = c => { const i = (motifs || []).findIndex((_, k) => hex(k) === c); return ENCRES[(i < 0 ? 0 : i) % ENCRES.length]; };
    return { ...nettoyer(mol.get_svg_with_highlights(JSON.stringify(o)), rang), f: formule(compter(mol)) };
  } finally {
    mol.delete();
  }
}

function reaction(R, smiles) {
  const parties = smiles.split('>');
  if (parties.length !== 3) return { e: 'réaction : attendu « réactifs>>produits » (ou « réactifs>agents>produits »)' };
  const cotes = [];
  for (const cote of [parties[0], parties[2]]) {
    const formules = [], total = {};
    for (const s of cote.split('.').filter(Boolean)) {
      const mol = R.get_mol(s);
      if (!mol) return { e: `SMILES invalide dans la réaction : ${s}` };
      const c = compter(mol);
      mol.delete();
      formules.push(formule(c));
      for (const [k, v] of Object.entries(c.n)) total[k] = (total[k] || 0) + v;
    }
    if (!formules.length) return { e: 'réaction sans réactif ou sans produit' };
    cotes.push({ formules, total });
  }
  const rxn = R.get_rxn(smiles, JSON.stringify({ useSmiles: true }));
  if (!rxn) return { e: 'réaction invalide' };
  try {
    // atomes numérotés ([CH3:1]) : chaque réactif garde sa couleur jusque dans les produits
    const suivi = /:\d+\]/.test(smiles);
    // RDKit ne suit pas les réglages de taille pour une réaction (liaison de 25 unités, lettre de 7,3 contre 9,5 dans
    // une molécule) : le dessin est agrandi d'autant par sa largeur annoncée, et le trait aminci pour compenser
    const dessin = nettoyer(rxn.get_svg_with_highlights(JSON.stringify({
      width: -1, height: -1, clearBackground: false, bondLineWidth: 1, highlightByReactant: suivi })));
    dessin.l *= 1.3; dessin.h *= 1.3;
    const [g, d] = cotes;
    const ecart = [...new Set([...Object.keys(g.total), ...Object.keys(d.total)])].sort()
      .filter(k => (g.total[k] || 0) !== (d.total[k] || 0)).map(k => `${k} ${g.total[k] || 0} → ${d.total[k] || 0}`).join(', ');
    return { ...dessin, f: `${g.formules.join(' + ')} → ${d.formules.join(' + ')}`, g: g.formules, d: d.formules, q: ecart };
  } finally {
    rxn.delete();
  }
}

let brut = '';
process.stdin.setEncoding('utf8');
process.stdin.on('data', d => { brut += d; });
process.stdin.on('end', async () => {
  const R = await require(path.join(DOSSIER, 'RDKit_minimal.js'))({ locateFile: f => path.join(DOSSIER, f) });
  R.disable_logging();
  const sortie = JSON.parse(brut).map(x => {
    try {
      return x.r ? reaction(R, x.s) : molecule(R, x.s, x.h);
    } catch (e) {
      return { e: String((e && e.message) || e) };
    }
  });
  process.stdout.write(JSON.stringify(sortie));
});
