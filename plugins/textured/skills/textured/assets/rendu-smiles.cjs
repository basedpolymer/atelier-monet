// Dessine des molécules à partir de leur SMILES, hors navigateur (bun ou node), avec SmilesDrawer.
// Entrée (stdin) : JSON [smiles, …] ; sortie : JSON [{s: svg, l: largeur, h: hauteur, f: formule brute} | {e: erreur}, …].
// Le dessin est monochrome (currentColor) : il suit le thème clair ou sombre de la page, comme un schéma.
'use strict';

// DOM minimal : SmilesDrawer ne fait que créer des éléments SVG, y poser des attributs et les assembler ; il mesure les
// étiquettes par une estimation quand le canevas n'a pas de contexte (son repli prévu pour node).
const echapper = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

class Texte {
  constructor(t) { this.data = String(t); this.parentNode = null; }
  get textContent() { return this.data; }
  serialiser() { return echapper(this.data); }
}

class Element {
  constructor(balise) { this.tagName = balise; this.attrs = new Map(); this.childNodes = []; this.parentNode = null; }
  setAttributeNS(ns, k, v) { this.attrs.set(k, String(v)); }
  setAttribute(k, v) { this.attrs.set(k, String(v)); }
  getAttribute(k) { return this.attrs.has(k) ? this.attrs.get(k) : null; }
  appendChild(c) { if (c.parentNode) c.parentNode.removeChild(c); c.parentNode = this; this.childNodes.push(c); return c; }
  removeChild(c) { const i = this.childNodes.indexOf(c); if (i >= 0) this.childNodes.splice(i, 1); c.parentNode = null; return c; }
  get firstChild() { return this.childNodes[0] || null; }
  get textContent() { return this.childNodes.map(c => c.textContent).join(''); }
  set textContent(t) { this.childNodes = [new Texte(t)]; }
  get style() { return {}; }
  serialiser() {
    const a = [...this.attrs].map(([k, v]) => ` ${k}="${echapper(v)}"`).join('');
    return `<${this.tagName}${a}>${this.childNodes.map(c => c.serialiser()).join('')}</${this.tagName}>`;
  }
}
class SVGSVGElement extends Element {}

globalThis.SVGSVGElement = SVGSVGElement;
globalThis.window = globalThis;
globalThis.document = {
  createElementNS: (ns, balise) => balise === 'svg' ? new SVGSVGElement(balise) : new Element(balise),
  createElement: balise => balise === 'canvas' ? { getContext: () => null } : new Element(balise),
  createTextNode: t => new Texte(t),
  getElementById: () => null,
  querySelectorAll: () => [],
};
require('./smiles-drawer.min.js');
const SD = globalThis.SmilesDrawer;

// Une couleur témoin pour tout : remplacée ensuite par currentColor.
const TEMOIN = '#010203';
const theme = { FOREGROUND: TEMOIN, BACKGROUND: '#fefdfc' };
for (const el of ['C', 'O', 'N', 'F', 'CL', 'BR', 'I', 'P', 'S', 'B', 'SI', 'H']) theme[el] = TEMOIN;

function nettoyer(noeud) {
  if (!(noeud instanceof Element)) return;
  // la feuille de styles de SmilesDrawer (classes .element et .sub, globales dans une page) part : textured.css la remplace
  noeud.childNodes = noeud.childNodes.filter(c => !(c instanceof Element && c.tagName === 'style'));
  for (const k of ['fill', 'stroke']) {
    const v = noeud.attrs.get(k);
    if (v === TEMOIN || (noeud.tagName === 'text' && v === '#ffffff')) noeud.attrs.set(k, 'currentColor');
  }
  const classe = noeud.attrs.get('class');
  if (classe === 'element') noeud.attrs.set('class', 'mol-at');
  if (classe === 'sub') noeud.attrs.set('class', 'mol-sub');
  noeud.childNodes.forEach(nettoyer);
}

function dessiner(smiles, rang) {
  return new Promise(resolve => {
    SD.parse(smiles, arbre => {
      try {
        const dessin = new SD.SvgDrawer({ width: 0, height: 0, scale: 1, compactDrawing: false, themes: { tx: theme } });
        const svg = new SVGSVGElement('svg');
        dessin.draw(arbre, svg, 'tx', null, false);
        nettoyer(svg);
        const vb = (svg.getAttribute('viewBox') || '0 0 0 0').split(/\s+/).map(Number);
        let texte = svg.serialiser();
        // identifiants stables et propres à chaque molécule (SmilesDrawer les tire au hasard)
        const ids = [...new Set([...texte.matchAll(/\bid="([^"]+)"/g)].map(m => m[1]))];
        ids.forEach((id, i) => {
          texte = texte.split(`id="${id}"`).join(`id="mol${rang}-${i}"`).split(`url(#${id})`).join(`url(#mol${rang}-${i})`);
        });
        resolve({ s: texte, l: vb[2], h: vb[3], f: dessin.getMolecularFormula() });
      } catch (e) {
        resolve({ e: String((e && e.message) || e) });
      }
    }, e => resolve({ e: String((e && e.message) || e) }));
  });
}

let brut = '';
process.stdin.setEncoding('utf8');
process.stdin.on('data', d => { brut += d; });
process.stdin.on('end', async () => {
  const sortie = [];
  for (const [i, smiles] of JSON.parse(brut).entries()) sortie.push(await dessiner(smiles, i + 1));
  process.stdout.write(JSON.stringify(sortie));
});
