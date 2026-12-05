// Rend des formules KaTeX hors navigateur (bun ou node). Entrée (stdin) : JSON [[tex, bloc], …] ;
// sortie : JSON [{h: html} | {e: erreur}, …]. mhchem ajoute \ce{…} (équations chimiques) et \pu{…} (unités).
'use strict';
const fs = require('fs');
const path = require('path');
const katex = require('./katex.min.js');
// mhchem est un module UMD qui attend « katex » ; lu comme un script, il prend l'objet qu'on lui tend.
new Function('self', fs.readFileSync(path.join(__dirname, 'mhchem.min.js'), 'utf8'))({ katex });
let brut = '';
process.stdin.setEncoding('utf8');
process.stdin.on('data', d => { brut += d; });
process.stdin.on('end', () => {
  const sortie = JSON.parse(brut).map(([tex, bloc]) => {
    try {
      return { h: katex.renderToString(tex, { displayMode: !!bloc, throwOnError: true, strict: 'ignore', trust: false }) };
    } catch (e) {
      return { e: String(e.message || e).replace(/^KaTeX parse error: /, '') };
    }
  });
  process.stdout.write(JSON.stringify(sortie));
});
