#!/usr/bin/env python3
"""cassetin : assemble une page complète à partir d'une source courte (Markdown ou fragment HTML).

    cassetin.py doc.md [-o doc.html] [--ouvrir] [--pdf] [--apercu] [--couverture [MOTIF]] [--planche [CHOIX]] [--icones] [--polices embarquees|locales] [--assets URL] [--images liees]
    cassetin.py --motifs ["sujet"]       # motifs de couverture par domaine, ou ceux qui conviennent au sujet
    cassetin.py --exporter DOSSIER      # feuille de style, moteur, KaTeX et polices, pour un site (mode --assets)

La source commence par un en-tête « clé: valeur » entre deux lignes « --- » (voir SKILL.md). Le script numérote
titres, figures et tableaux, construit le plan, rend les formules (KaTeX, par node), embarque polices et images,
ne garde que les styles utilisés, pose les métadonnées et la politique de sécurité, puis contrôle le résultat.
--pdf (doc.pdf, A4) et --apercu (image de partage 1200 × 630) passent par Chrome sans interface, ou Edge sous Windows ;
CASSETIN_NAVIGATEUR (chemin d'un exécutable Chromium) impose le navigateur.
Code de sortie : 0 (page écrite, avertissements éventuels), 1 (erreur d'usage), 2 (page écrite avec des erreurs).
"""
import argparse
import base64
import difflib
import hashlib
import html
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unicodedata
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse

import biblio
import couverture
import graphique
import ia
import icone

ICI = Path(__file__).resolve().parent
ASSETS = ICI / "assets"
FEUILLES = ("cassetin.css", "couverture.css")  # lues à la suite : mêmes blocs « /*@ nom | motif */ »

TEXTES = {
    "fr": {"plan": "Sommaire", "evite": "Aller au contenu", "fig": "Figure", "tab": "Tableau", "theme": "Thème", "bplan": "Sommaire : afficher ou masquer",
           "reffig": "figure", "reftab": "tableau", "demo": "Démonstration", "corr": "Correction", "indice": "Indice",
           "plus": "Pour aller plus loin", "deplier": "Tout déplier ou tout replier", "reinit": "Réinitialiser QCM et jouets",
           "prio": "Priorités : tout", "chapitre": "Chapitre", "prec": "← précédent", "suiv": "suivant →", "accueil": "Accueil du cours",
           "prio_pour": "Priorités pour", "prio_titre": "Priorités de révision", "ce_chap": "Ce chapitre",
           "niveaux": {3: "incontournable", 2: "important", 1: "approfondissement"}, "prio_mot": "Priorité",
           "avert": "Avertissement", "compris": "J’ai compris"},
    "en": {"plan": "Contents", "evite": "Skip to content", "fig": "Figure", "tab": "Table", "theme": "Theme", "bplan": "Contents: show or hide",
           "reffig": "Figure", "reftab": "Table", "demo": "Proof", "corr": "Solution", "indice": "Hint",
           "plus": "Going further", "deplier": "Expand or collapse all", "reinit": "Reset quizzes and toys",
           "prio": "Priorities: all", "chapitre": "Chapter", "prec": "← previous", "suiv": "next →", "accueil": "Course home",
           "prio_pour": "Priorities for", "prio_titre": "Revision priorities", "ce_chap": "This chapter",
           "niveaux": {3: "essential", 2: "important", 1: "further"}, "prio_mot": "Priority",
           "avert": "Warning", "compris": "Got it"},
}
# encres de risographie : celle d'une page sans « tirage: » est tirée de son titre (du nom du cours pour un cours)
ENCRES = ["#0078bf", "#00a95c", "#ff48b0", "#ff6c2f", "#00838a", "#765ba7", "#f15060", "#3255a4", "#bb8b41", "#62a8e5",
          "#a75154", "#4a9d7f"]
# ce qu'un chapitre reprend de l'en-tête de l'accueil de son cours, s'il ne le dit pas lui-même
HERITES = ("tirage", "densite", "auteur", "ia", "ia-detail", "lang", "pied", "prive", "icone", "polices", "numeros", "epreuve", "avertissement", "biblio")
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
REPLIS = ("demo", "corr", "indice", "plus")
TITRE_H4 = ("exo", "jouet", "carte")
# les blocs « ::: nom » de la documentation ; un autre nom passe sans style et sans erreur de pandoc, d'où un avis quand
# ni les feuilles du gabarit ni un <style> de la source ne le mettent en forme (un nom de LaTeX, « definition », par ex.)
BLOCS = ("chapeau", "def", "res", "retenir", "piege", "remarque", "exemple", "methode", "demo", "plus", "cartes", "carte",
         "figures", "large", "paysage", "molecule", "reaction", "graphique", "exo", "indice", "corr", "chapitres", "couverture", "icone", "bibliographie", "fond", "chiffres")
BLOCS_VOISINS = {"definition": "def", "theoreme": "res", "resultat": "res", "propriete": "res", "proposition": "res",
                 "lemme": "res", "attention": "piege", "preuve": "demo", "demonstration": "demo", "exercice": "exo",
                 "correction": "corr", "solution": "corr", "tuiles": "chiffres", "note": "remarque", "important": "retenir", "resume": "retenir",
                 "graphe": "graphique", "diagramme": "graphique", "barres": "graphique", "courbe": "graphique", "chart": "graphique"}
# un titre de ces encadrés qui ne dit que le genre du bloc (« À retenir », « Piège ») devient une étiquette (data-etiq),
# et son titre en gras ne s'affiche plus (.bloc-titre.generique) ; un vrai titre, ou pas de titre : pas d'étiquette
ETIQUETES = ("retenir", "piege", "remarque", "exemple", "methode")
GENERIQUES = {"a retenir", "retenir", "piege", "pieges", "attention", "remarque", "remarques", "note", "nota", "exemple",
              "exemples", "methode", "important", "a noter", "en resume", "resume", "key point", "remember", "remark",
              "example", "method", "warning", "pitfall", "watch out", "caution"}
VIDES = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
FERMETURE_LIBRE = {"p", "li", "td", "th", "tr", "dt", "dd", "thead", "tbody", "tfoot", "colgroup", "option", "caption"}
LOCALES = {
    "mlmroman10-regular": "MLMRoman10-Regular", "mlmroman10-bold": "MLMRoman10-Bold", "mlmroman10-italic": "MLMRoman10-Italic",
    "mlmroman10-bolditalic": "MLMRoman10-BoldItalic", "newcmsans10-book": "NewCMSans10-Book", "newcmsans10-bold": "NewCMSans10-Bold",
    "newcmsans10-bookoblique": "NewCMSans10-BookOblique", "newcmsans10-boldoblique": "NewCMSans10-BoldOblique",
    "newcmmono10-book": "NewCMMono10-Book", "texgyrechorus-mediumitalic": "TeXGyreChorus-MediumItalic",
}
TOUJOURS = {"mlmroman10-regular", "mlmroman10-bold", "mlmroman10-italic", "newcmsans10-book", "newcmsans10-bold"}
# polices de KaTeX exportées pour un site (--exporter) : un fichier par fonte, nommé comme dans la distribution de KaTeX
STYLES_KATEX = {("400", "normal"): "Regular", ("700", "normal"): "Bold", ("400", "italic"): "Italic", ("700", "italic"): "BoldItalic"}
# images : largeur de la colonne (41em à .9375rem, 44em à .875rem en densité compacte), pour « sizes » de srcset
TAILLES_IMAGE = "(min-width: 41rem) 38.5rem, calc(100vw - 2.5rem)"
PROTEGE = re.compile(r"<(script|style|pre|textarea)\b[^>]*>.*?</\1\s*>", re.S | re.I)
PROTEGE_MATH = re.compile(r"<(script|style|pre|textarea|code)\b[^>]*>.*?</\1\s*>", re.S | re.I)
LISTE = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2.5 4h1M6 4h7.5M2.5 8h1M6 8h7.5M2.5 12h1M6 12h7.5"/></svg>'
AUTO = '<svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="5.6"/><path d="M8 2.4a5.6 5.6 0 0 1 0 11.2z" fill="currentColor"/></svg>'
LUNE = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M13.5 9.6A6 6 0 0 1 6.4 2.5a6 6 0 1 0 7.1 7.1z"/></svg>'
# tout déplier : chevrons vers l'extérieur ; une fois tout déplié, vers l'intérieur (tout replier)
DEPLIER = ('<svg viewBox="0 0 16 16" aria-hidden="true"><path class="dehors" d="M4.5 6.2 8 2.7l3.5 3.5M4.5 9.8 8 13.3l3.5-3.5"/>'
           '<path class="dedans" d="M4.5 2.7 8 6.2l3.5-3.5M4.5 13.3 8 9.8l3.5 3.5"/></svg>')
REINIT = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3.2 8a4.8 4.8 0 1 0 1.5-3.5M3 2.6v2.6h2.6"/></svg>'
ETOILE = ('<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 1.9l1.8 3.8 4.1.5-3 2.9.8 4.1L8 11.2l-3.7 2 .8-4.1-3-2.9 '
          '4.1-.5z"/></svg>')
# amorce des jouets : Cours.pret(fn) met fn en attente jusqu'à l'arrivée de la boîte à outils (fin de page)
AMORCE_COURS = "window.Cours=window.Cours||{_p:[],pret:function(f){this._p.push(f)}};"

avis, erreurs = [], []


def hors(motif, texte, fn):
    """Applique fn aux portions de texte situées hors des blocs protégés (script, style, pre…)."""
    morceaux, fin = [], 0
    for m in motif.finditer(texte):
        morceaux.append(fn(texte[fin:m.start()]))
        morceaux.append(m.group(0))
        fin = m.end()
    morceaux.append(fn(texte[fin:]))
    return "".join(morceaux)


def nu(fragment):
    """Texte d'un fragment HTML, sans balises ni formules."""
    t = re.sub(r"<[^>]+>", "", fragment)
    t = re.sub(r"\\\((.+?)\\\)", lambda m: m.group(1), t, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(t)).strip()


def slug(texte):
    t = unicodedata.normalize("NFD", texte.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:60].strip("-") or "section"
    return "s-" + t if t[0].isdigit() else t


def attributs(chaine):
    return {m.group(1).lower(): (m.group(2) if m.group(2) is not None else "") for m in re.finditer(r'([\w:-]+)(?:\s*=\s*"([^"]*)")?', chaine)}


def fin_balise(texte, debut, balise):
    """Position du </balise> qui ferme l'élément dont le contenu commence à « debut »."""
    niveau = 1
    for m in re.compile(rf"<(/?){balise}\b[^>]*>", re.I).finditer(texte, debut):
        niveau += -1 if m.group(1) else 1
        if niveau == 0:
            return m.start(), m.end()
    return None


# ---------- source ----------

def lire_source(chemin):
    brut = sys.stdin.read() if str(chemin) == "-" else Path(chemin).read_text(encoding="utf-8")
    return entete(brut)


def entete(brut):
    """En-tête « clé: valeur » entre deux lignes « --- » : (meta, reste du texte)."""
    meta = {}
    m = re.match(r"\s*---[ \t]*\n(.*?)\n---[ \t]*(?:\n|$)", brut, re.S)
    if m:
        for ligne in m.group(1).splitlines():
            if ":" in ligne and not ligne.lstrip().startswith("#"):
                cle, valeur = ligne.split(":", 1)
                meta[cle.strip().lower()] = valeur.strip().strip('"')
        brut = brut[m.end():]
    return meta, brut


def classes_connues(texte):
    """Les classes que la page saura mettre en forme : blocs documentés, feuilles du gabarit, <style> de la source."""
    feuilles = "".join((ASSETS / f).read_text(encoding="utf-8") for f in FEUILLES)
    feuilles += " ".join(re.findall(r"<style\b[^>]*>(.*?)</style\s*>", texte, re.S | re.I))
    feuilles = re.sub(r"url\([^)]*\)|\d*\.\d+", "", feuilles)   # ni adresses ni nombres décimaux (« .5em »)
    return set(BLOCS) | set(re.findall(r"\.([A-Za-z][\w-]*)", feuilles))


def bloc_inconnu(nom):
    """L'avis d'un bloc sans style, avec le nom voisin du gabarit quand il y en a un."""
    simple = unicodedata.normalize("NFD", nom.lower()).encode("ascii", "ignore").decode()
    voisin = BLOCS_VOISINS.get(simple) or next(iter(difflib.get_close_matches(simple, BLOCS, n=1, cutoff=0.75)), None)
    suite = f"« ::: {voisin} » ?" if voisin else "blocs : " + ", ".join(BLOCS[:15])
    return f"bloc « {nom} » inconnu du gabarit, rendu sans style : {suite}"


def morceau_source(dossier, cible):
    """Le bloc d'identifiant donné dans une source Markdown (« fichier.md#id »), mot pour mot ; None s'il n'y est pas.
    Un bloc « ::: », une section jusqu'au titre suivant de même rang, un élément HTML, un tableau avec sa légende, ou un paragraphe."""
    nom, _, ident = cible.partition("#")
    fichier = Path(dossier) / nom
    if not ident or not fichier.is_file():
        return None
    lignes = fichier.read_text(encoding="utf-8").splitlines()
    ici = re.compile(rf'\{{[^}}]*#{re.escape(ident)}(?=[\s}}])|\bid="{re.escape(ident)}"')
    i = next((n for n, x in enumerate(lignes) if ici.search(x)), None)
    if i is None:
        return None
    if re.match(r"\s*:{3,}", lignes[i]):
        niveau, j = 0, i
        while j < len(lignes):
            if re.match(r"\s*:{3,}\s*[\w{]", lignes[j]):
                niveau += 1
            elif re.match(r"\s*:{3,}\s*$", lignes[j]):
                niveau -= 1
            j += 1
            if not niveau:
                break
        return "\n".join(lignes[i:j])
    titre = re.match(r"(#+)\s", lignes[i])
    if titre:
        j = next((n for n in range(i + 1, len(lignes)) if re.match(rf"#{{1,{len(titre[1])}}}\s", lignes[n])), len(lignes))
        return "\n".join(lignes[i:j]).rstrip()
    bloc = re.match(r"\s*<(\w+)\b[^>]*>", lignes[i])
    if bloc:
        reste = "\n".join(lignes[i:])
        fin = fin_balise(reste, bloc.end(), bloc[1])
        return reste[:fin[1]] if fin else None
    a = b = i
    while a and lignes[a - 1].strip():
        a -= 1
    if lignes[i].startswith(":") and a == i:   # légende d'un tableau : le tableau est au-dessus de la ligne vide
        a = max(0, i - 1)
        while a and lignes[a - 1].strip():
            a -= 1
    while b + 1 < len(lignes) and lignes[b + 1].strip():
        b += 1
    return "\n".join(lignes[a:b + 1]).strip("\n")


def extraits(texte, dossier):
    """« ::: source {de="chapitre.md#id"} » puis « ::: » : le passage tiré du fichier, en bloc de code."""
    def un(m):
        morceau = morceau_source(dossier, m[2])
        if morceau is None:
            erreurs.append(f"extrait de source introuvable : {m[2]}")
            return ""
        barre = "`" * max(4, 1 + max((len(x) for x in re.findall(r"`+", morceau)), default=0))
        return f"{barre}markdown\n{morceau}\n{barre}"
    # un bloc de code qui montre la syntaxe reste tel quel
    return re.sub(r'^(```+|~~~+)[^\n]*\n.*?^\1[ \t]*$|^:::+[ \t]*source[ \t]*\{de="([^"]+)"\}[ \t]*\n(?:[ \t]*\n)*:::+[ \t]*$',
                  lambda m: un(m) if m[2] else m[0], texte, flags=re.M | re.S)


def markdown(texte):
    """Markdown vers HTML par pandoc. « ::: classe Titre » ouvre un bloc, « ::: » le ferme."""
    if not shutil.which("pandoc"):
        sys.exit("cassetin : pandoc est introuvable ; écrire la source en HTML (.tx.html) ou installer pandoc.")
    connues = classes_connues(texte)
    lignes, cloture = [], None
    source = texte.splitlines()
    i = -1
    while i + 1 < len(source):
        i += 1
        ligne = source[i]
        m = re.match(r"\s*(```+|~~~+)", ligne)
        if m:
            if cloture is None:
                cloture = m.group(1)[0]
            elif m.group(1)[0] == cloture:
                cloture = None
        elif cloture is None and re.match(r'\s*<div\b[^>]*\bclass="(?:[^"]*\s)?(?:jouet|qcm|qnum)\b', ligne):
            # jouet, QCM, question numérique : passés tels quels (bloc brut), sinon pandoc lit leur contenu comme du
            # Markdown et casse les <label> écrits sur plusieurs lignes ; les formules \( \) y sont rendues plus tard
            bloc, niveau = [], 0
            while i < len(source):
                bloc.append(source[i])
                niveau += len(re.findall(r"<div\b", source[i])) - len(re.findall(r"</div\s*>", source[i]))
                if niveau <= 0:
                    break
                i += 1
            barre = "~" * max(8, 1 + max((len(x) for x in re.findall(r"~+", "\n".join(bloc))), default=0))
            lignes += ["", barre + "{=html}"] + bloc + [barre, ""]
            continue
        elif cloture is None:
            m = re.match(r"\s*:{3,}\s*([A-Za-z][\w-]*)", ligne)
            if m and m.group(1) not in connues:
                avis.append(bloc_inconnu(m.group(1)))
            # « ::: exo Titre {prio=3} » → « ::: {.exo titre="Titre" prio=3} » ; « ::: exo {prio=3} » aussi
            m = re.match(r"^(\s*:{3,})\s*([A-Za-z][\w-]*)\s+(\S.*?)\s*:*\s*$", ligne)
            if m:
                titre, attrs = m.group(3), ""
                a = re.fullmatch(r"(.*?)\s*\{([^{}]*)\}", titre)
                if a:
                    titre, attrs = a.group(1), " " + a.group(2).strip()
                titre = titre.replace("\\", "\\\\").replace('"', '\\"')
                titre_attr = f' titre="{titre}"' if titre else ""
                ligne = f"{m.group(1)} {{.{m.group(2)}{titre_attr}{attrs}}}"
        lignes.append(ligne)
    # mark : ==texte== (pandoc 3) ; un pandoc plus ancien s'en passe, <mark>texte</mark> y reste possible
    for mark in ("+mark", ""):
        commande = ["pandoc", "-f", "markdown+fenced_divs+bracketed_spans+smart+tex_math_single_backslash" + mark, "-t", "html5", "--mathjax", "--wrap=none"]
        r = subprocess.run(commande, input="\n".join(lignes), capture_output=True, text=True)
        if r.returncode == 0 or "mark" not in r.stderr:
            break
    if r.returncode != 0:
        sys.exit("cassetin : pandoc a échoué : " + r.stderr.strip())
    return coloration(r.stdout)


def coloration(corps):
    """Blocs de code colorés par pandoc (un bloc ouvert par ```python, ```bash… ; sans langue, pas de couleur) : on garde
    ses <span class="kw">, <span class="st">… (teintes Catppuccin dans cassetin.css) et on retire son enveloppe, ses
    ancres et ses <span> de ligne, pour retrouver <pre class="langue"><code>."""
    def bloc(m):
        code = re.sub(r'<a href="#cb\d+-\d+"[^>]*></a>', "", m.group(2))
        code = re.sub(r'^<span id="cb\d+-\d+">(.*)</span>$', r"\1", code, flags=re.M)
        return f'<pre class="{m.group(1)}"><code>{code}</code></pre>'
    return re.sub(r'<div class="sourceCode" id="cb\d+"><pre\s+class="sourceCode ([^"]*)"><code class="sourceCode[^"]*">(.*?)</code></pre></div>',
                  bloc, corps, flags=re.S)


# ---------- transformations du corps ----------

class Structure(HTMLParser):
    """Repère, dans l'ordre, les titres « de structure » (hors encadré, carte, figure…)."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.pile, self.titres, self.pre = [], [], 0

    def handle_starttag(self, tag, attrs):
        if tag in VIDES:
            return
        if tag == "pre":
            self.pre += 1
        if re.fullmatch(r"h[1-6]", tag) and not self.pre:
            self.titres.append(all(t in ("section", "main", "article") for t in self.pile))
        self.pile.append(tag)

    def handle_endtag(self, tag):
        if tag in self.pile:
            while self.pile and self.pile.pop() != tag:
                pass
            if tag == "pre":
                self.pre -= 1


def blocs_titres(corps, T):
    """data-titre → titre réel (lisible, sélectionnable) ; div.demo, .corr, .indice, .plus → <details>."""
    motif = re.compile(r"<(div|section|aside|details)\b([^>]*)>", re.I)
    for m in reversed(list(motif.finditer(corps))):
        a = attributs(m.group(2))
        classes = a.get("class", "").split()
        titre = a.get("data-titre")
        repli = next((c for c in classes if c in REPLIS), None) if m.group(1).lower() == "div" else None
        genre = next((c for c in classes if c in ETIQUETES), None) if m.group(1).lower() == "div" and not repli else None
        generique = False
        if genre and titre and "data-etiq" not in a:
            cle = re.sub(r"[.:!…\s]+$", "", unicodedata.normalize("NFD", nu(titre)).encode("ascii", "ignore").decode().lower())
            generique = cle in GENERIQUES
            if generique:
                etiq = re.sub(r"[.:!…\s]+$", "", nu(titre))
                corps = corps[:m.start()] + f'<{m.group(1)}{m.group(2)} data-etiq="{html.escape(etiq)}">' + corps[m.end():]
                m = motif.match(corps, m.start())
        if titre is None and not repli:
            continue
        reste = re.sub(r'\s*data-titre="[^"]*"', "", m.group(2))
        if repli:
            fin = fin_balise(corps, m.end(), "div")
            if not fin:
                continue
            if repli == "demo":
                resume = f'<span class="etiq">{T["demo"]}</span>' + (f" {titre}" if titre else "")
            else:
                resume = titre or T[repli]
            dedans = corps[m.end():fin[0]]
            corps = (corps[:m.start()] + f"<details{reste}><summary>{resume}</summary><div class=\"corps\">{dedans}</div></details>"
                     + corps[fin[1]:])
        elif any(c in TITRE_H4 for c in classes):
            corps = corps[:m.start()] + f"<{m.group(1)}{reste}><h4>{titre}</h4>" + corps[m.end():]
        else:
            point = "" if re.search(r"[.?!:…]$", nu(titre)) else "."
            classe = "bloc-titre generique" if generique else "bloc-titre"
            corps = corps[:m.start()] + f'<{m.group(1)}{reste}><p class="{classe}">{titre}{point}</p>' + corps[m.end():]
    return corps


def titres(corps, meta):
    """Identifiants, numéros et plan. Rend (corps, plan, étiquettes des renvois)."""
    s = Structure()
    s.feed(PROTEGE.sub("", corps))
    structure = iter(s.titres)
    numeroter = meta.get("numeros", "oui") != "non"
    vus, plan, etiquettes, compte = set(re.findall(r'\bid="([^"]+)"', corps)), [], {}, [0, 0]

    def un(m):
        niveau, attrs, dedans = int(m.group(1)), m.group(2), m.group(3)
        if not next(structure, False) or niveau not in (2, 3):
            return m.group(0)
        a = attributs(attrs)
        ident = a.get("id")
        if not ident:
            ident = base = slug(nu(dedans))
            n = 2
            while ident in vus:
                ident, n = f"{base}-{n}", n + 1
            vus.add(ident)
            attrs += f' id="{ident}"'
        numero = ""
        hors_numeros = re.search(r"\b(unnumbered|sans-num)\b", a.get("class", ""))
        if numeroter and not hors_numeros and 'class="num"' not in dedans:
            if niveau == 2:
                compte[0] += 1
                compte[1] = 0
                numero = str(compte[0])
            elif compte[0]:
                compte[1] += 1
                numero = f"{compte[0]}.{compte[1]}"
        deja = re.match(r'\s*<span class="num">(.*?)</span>', dedans)
        if deja:
            numero, dedans = nu(deja.group(1)), dedans[deja.end():]
        prefixe = f'<span class="num">{numero}</span>' if numero else ""
        plan.append((niveau, ident, prefixe + dedans.strip()))
        etiquettes[ident] = f"§\u00a0{numero}" if numero else nu(dedans)
        return f"<h{niveau}{attrs}>{prefixe}{dedans}</h{niveau}>"

    corps = hors(PROTEGE, corps, lambda t: re.sub(r"<h([1-6])\b([^>]*)>(.*?)</h\1\s*>", un, t, flags=re.S))
    return corps, plan, etiquettes


def niveaux_blocs(corps, plan):
    """Titre d'un jouet, d'un exercice ou d'une carte (<h4> de la source, ou posé par blocs_titres) : un niveau sous la
    section qui le contient (h3 sous un h2, h4 sous un h3), et les titres qu'il contient décalés d'autant. Les titres
    se suivent alors sans saut pour les lecteurs d'écran (un h4 juste après un h2 en serait un)."""
    places = []
    for niveau, ident, _ in plan:
        m = re.search(rf'<h{niveau}\b[^>]*\bid="{re.escape(ident)}"', corps)
        if m:
            places.append((m.start(), niveau))
    places.sort()
    for m in reversed(list(re.finditer(r"<(div|section|aside)\b([^>]*)>(\s*)<h4\b", corps, re.I))):
        if not any(c in TITRE_H4 for c in attributs(m.group(2)).get("class", "").split()):
            continue
        avant = [n for p, n in places if p < m.start()]
        ecart = (avant[-1] if avant else 1) + 1 - 4
        fin = fin_balise(corps, m.start(3), m.group(1)) if ecart < 0 else None
        if fin:
            dedans = re.sub(r"<(/?)h([4-6])\b", lambda x: f"<{x.group(1)}h{int(x.group(2)) + ecart}", corps[m.start(3):fin[0]])
            corps = corps[:m.start(3)] + dedans + corps[fin[0]:]
    return corps


def dans_bloc_large(corps, pos):
    """La position « pos » est-elle dans un bloc ::: large ou ::: paysage ?"""
    for m in re.finditer(r'<div\b[^>]*class="(?:[^"]*\s)?(?:large|paysage)(?:\s[^"]*)?"[^>]*>', corps[:pos]):
        fin = fin_balise(corps, m.end(), "div")
        if fin and fin[0] > pos:
            return True
    return False


def figures_tableaux(corps, T, etiquettes):
    compte = {"fig": 0, "tab": 0}

    def figure(m):
        attrs, dedans = m.group(1), m.group(2)
        leg = re.search(r"<figcaption\b([^>]*)>(.*?)</figcaption>", dedans, re.S)
        if not leg:
            return m.group(0)
        compte["fig"] += 1
        n = compte["fig"]
        ident = attributs(attrs).get("id")
        if not ident:
            ident = f"fig-{n}"
            attrs += f' id="{ident}"'
        etiquettes[ident] = f'{T["reffig"]} {n}'
        texte = leg.group(2).strip()
        if not re.match(rf'(<b>|{T["fig"]}\b)', texte):
            texte = f'<b>{T["fig"]} {n} /</b> {texte}'
        lattrs = re.sub(r'\s*aria-hidden="true"', "", leg.group(1))
        dedans = dedans[:leg.start()] + f"<figcaption{lattrs}>{texte}</figcaption>" + dedans[leg.end():]
        return f"<figure{attrs}>{dedans}</figure>"

    def tableau(m):
        attrs, dedans = m.group(1), m.group(2)
        # pandoc fixe des largeurs (<colgroup>) d'après les tirets de la ligne d'alignement dès qu'une ligne de la
        # source est longue : des parts égales, qui étirent « Année » et serrent la colonne de texte. Sans elles, le
        # navigateur répartit d'après le contenu.
        dedans = re.sub(r"\s*<colgroup>(?:\s*<col\b[^>]*>)*\s*</colgroup>", "", dedans)
        leg = re.search(r"<caption\b([^>]*)>(.*?)</caption>", dedans, re.S)
        nom = f' aria-label="{T["tab"]}"'
        if leg:
            compte["tab"] += 1
            n = compte["tab"]
            ident = attributs(attrs).get("id")
            # pandoc d'avant 3.2 laisse « {#tab-id} » dans le texte de la légende : on le reprend comme identifiant
            reste = re.search(r"\s*\{#([\w:.-]+)((?:\s+\.[\w-]+)*)\}\s*((?:</p>)?)\s*$", leg.group(2))
            if reste:
                texte_leg = leg.group(2)[:reste.start()] + reste.group(3)
                dedans = dedans[:leg.start(2)] + texte_leg + dedans[leg.end(2):]
                leg = re.search(r"<caption\b([^>]*)>(.*?)</caption>", dedans, re.S)
                if not ident:
                    ident = reste.group(1)
                    attrs += f' id="{ident}"'
                if reste.group(2).strip():      # « {#tab-id .triable} »
                    attrs += f' class="{" ".join(c.strip(".") for c in reste.group(2).split())}"'
            if not ident:
                ident = f"tab-{n}"
                attrs += f' id="{ident}"'
            etiquettes[ident] = f'{T["reftab"]} {n}'
            texte = re.sub(r"^<p>(.*)</p>$", r"\1", leg.group(2).strip(), flags=re.S)
            if not re.match(rf'(<b>|{T["tab"]}\b)', texte):
                texte = f'<b>{T["tab"]} {n} /</b> {texte}'
            dedans = dedans[:leg.start()] + f'<caption id="{ident}-legende">{texte}</caption>' + dedans[leg.end():]
            nom = f' aria-labelledby="{ident}-legende"'
        table = f"<table{attrs}>{dedans}</table>"
        ligne1 = re.search(r"<tr\b[^>]*>(.*?)</tr>", dedans, re.S)
        colonnes = len(re.findall(r"<t[hd]\b", ligne1.group(1))) if ligne1 else 0
        avant = corps[:m.start()].rstrip()
        if re.search(r'<div\b[^>]*class="[^"]*\btableau\b[^"]*"[^>]*>$', avant):
            return table   # l'auteur a écrit son propre cadre : sa largeur est la sienne
        if colonnes >= 4 and not dans_bloc_large(corps, m.start()):
            nom_t = nu(leg.group(2))[:50] if leg else f"{colonnes} colonnes"
            avis.append(f"tableau de {colonnes} colonnes dans la colonne de texte ({nom_t}) : l'entourer de « ::: large »")
        return f'<div class="tableau" role="region" tabindex="0"{nom}>{table}</div>'

    # une figure montrée dans un <pre> ou un script reste telle quelle ; une figure qui contient un <pre> est numérotée
    proteges = [m.span() for m in PROTEGE.finditer(corps)]
    corps = re.sub(r"<figure\b([^>]*)>(.*?)</figure>",
                   lambda m: m.group(0) if any(d <= m.start() < f for d, f in proteges) else figure(m), corps, flags=re.S)
    corps = re.sub(r"<table\b([^>]*)>(.*?)</table>", tableau, corps, flags=re.S)
    return corps


def largeurs_blocs(corps):
    """Bloc large qui ne tient qu'un schéma SVG sans width : largeur à la mesure de sa viewBox (un peu agrandie), entre
    la colonne et la pleine largeur, pour que son texte garde à peu près la taille du texte courant."""
    for m in reversed(list(re.finditer(r'<div class="large"([^>]*)>', corps))):
        if "--large" in m.group(1):
            continue
        fin = fin_balise(corps, m.end(), "div")
        if not fin:
            continue
        dedans = corps[m.end():fin[0]]
        svgs = re.findall(r"<figure\b[^>]*>\s*<svg\b([^>]*)>", dedans)
        if len(svgs) != 1 or re.search(r'class="(?:jouet|tableau)\b', dedans):
            continue
        a = attributs(svgs[0])
        nombres = re.findall(r"-?[\d.]+", a.get("viewbox") or a.get("viewBox") or "")
        if "width" in a or len(nombres) != 4:
            continue
        em = float(nombres[2]) / 15 * 1.05
        if em < 57:
            corps = corps[:m.start()] + f'<div class="large" style="--large:{max(em, 41):.1f}em"{m.group(1)}>' + corps[m.end():]
    return corps


def sections_repliees(corps):
    """« ### Titre {.repli} » : la sous-section, jusqu'au titre suivant de même niveau ou au-dessus, se replie sous son
    titre, qui garde son numéro, son ancre et ses renvois ; « {.repli .ouvert} » : dépliée à l'ouverture de la page."""
    motif = re.compile(r'<h([23])\b([^>]*\bclass="[^"]*\brepli\b[^"]*"[^>]*)>.*?</h\1\s*>', re.S)
    for m in reversed(list(motif.finditer(corps))):
        fin = len(corps)
        for t in re.finditer(rf'(?:<details class="section"[^>]*><summary>)?<h[2-{m.group(1)}]\b', corps[m.end():]):
            dedans = corps[m.end():m.end() + t.start()]
            # un titre à l'intérieur d'un bloc (jouet, carte) n'arrête pas la section
            if len(re.findall(r"<(?:div|details|section)\b", dedans)) == len(re.findall(r"</(?:div|details|section)\s*>", dedans)):
                fin = m.end() + t.start()
                break
        ouvert = " open" if re.search(r'class="[^"]*\bouvert\b', m.group(2)) else ""
        corps = (corps[:m.start()] + f'<details class="section"{ouvert}><summary>{m.group(0)}</summary>\n<div class="corps">'
                 + corps[m.end():fin].strip() + "</div></details>\n" + corps[fin:])
    return corps


PROTEGE_TYPO = re.compile(r"<(script|style|pre|textarea|code|kbd|samp)\b[^>]*>.*?</\1\s*>"
                          r'|<span class="math (?:inline|display)">.*?</span>'
                          r"|\\\(.*?\\\)|\\\[.*?\\\]", re.S | re.I)


def espaces_fines(corps):
    """Typographie française : espace fine insécable (U+202F) avant « : ; ! ? » et à l'intérieur des guillemets, à la
    place d'une espace ordinaire, pour que la ponctuation haute ne parte jamais seule en début de ligne. Texte seul :
    ni balises ni attributs, ni code, ni formules (pandoc ne le fait pas, et le HTML brut d'une légende non plus)."""
    def texte(t):
        t = re.sub(r"(?:(?<=\S)|^) +([:;!?»])", "\u202f\\1", t)
        return re.sub(r"« +(?=\S)", "«\u202f", t)
    return hors(PROTEGE_TYPO, corps, lambda t: re.sub(r"(?<=>)[^<>]+|^[^<>]+", lambda m: texte(m.group(0)), t))


def renvois(corps, etiquettes):
    def un(m):
        cible = m.group(2)
        if cible in etiquettes:
            return f"{m.group(1)}{etiquettes[cible]}</a>"
        avis.append(f"renvoi vide vers #{cible} : cible sans numéro ni titre")
        return m.group(0)
    return re.sub(r'(<a\b[^>]*href="#([^"]+)"[^>]*>)\s*</a>', un, corps)


def taille_image(d):
    try:
        if d[:8] == b"\x89PNG\r\n\x1a\n":
            return struct.unpack(">II", d[16:24])
        if d[:6] in (b"GIF87a", b"GIF89a"):
            return struct.unpack("<HH", d[6:10])
        if d[:4] == b"RIFF" and d[8:12] == b"WEBP":
            if d[12:16] == b"VP8X":
                return (int.from_bytes(d[24:27], "little") + 1, int.from_bytes(d[27:30], "little") + 1)
            if d[12:16] == b"VP8 ":
                l, h = struct.unpack("<HH", d[26:30])
                return (l & 0x3FFF, h & 0x3FFF)
            if d[12:16] == b"VP8L":
                b = int.from_bytes(d[21:25], "little")
                return ((b & 0x3FFF) + 1, ((b >> 14) & 0x3FFF) + 1)
        if d[:2] == b"\xff\xd8":
            i = 2
            while i < len(d) - 9:
                if d[i] != 0xFF:
                    i += 1
                    continue
                marque = d[i + 1]
                if 0xC0 <= marque <= 0xCF and marque not in (0xC4, 0xC8, 0xCC):
                    h, l = struct.unpack(">HH", d[i + 5:i + 9])
                    return (l, h)
                i += 2 + int.from_bytes(d[i + 2:i + 4], "big")
    except (struct.error, IndexError):
        pass
    return None


def images(corps, dossier, embarquer):
    types = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp",
             ".svg": "image/svg+xml", ".avif": "image/avif"}
    rang = [0]

    def un(m):
        attrs = m.group(1)
        a = attributs(attrs)
        src = a.get("src", "")
        rang[0] += 1
        if "alt" not in a:
            avis.append(f"image sans alt : {src[:60]} (alt=\"\" si elle est décorative)")
        if "decoding" not in a:
            attrs += ' decoding="async"'
        if rang[0] > 1 and "loading" not in a:
            attrs += ' loading="lazy"'
        # adresse web (y compris « /chemin » depuis la racine d'un site) : laissée telle quelle, sans contrôle
        if src and not re.match(r"(https?:|data:|/|blob:)", src):
            chemin = (dossier / html.unescape(src)).resolve()
            if not chemin.is_file():
                avis.append(f"image introuvable : {src}")
            else:
                donnees = chemin.read_bytes()
                t = taille_image(donnees)
                if t and "width" not in a and "height" not in a:
                    l, h = (t[0] // 2, t[1] // 2) if "@2x" in chemin.name else t
                    attrs += f' width="{l}" height="{h}"'
                    a["width"] = str(t[0])
                mime = types.get(chemin.suffix.lower())
                if embarquer and mime and len(donnees) <= 1_500_000:
                    uri = f"data:{mime};base64,{base64.b64encode(donnees).decode()}"
                    attrs = attrs.replace(f'src="{src}"', f'src="{uri}"')
                elif embarquer:
                    avis.append(f"image laissée en lien (plus de 1,5 Mo ou format inconnu) : {src}")
        # « largeurs="800 1200" » : réductions nom-800.ext, nom-1200.ext à côté de l'image (liée), en srcset ; la page
        # en colonne n'en demande pas plus qu'elle n'affiche (« sizes » de la source, sinon la colonne)
        if "data-largeurs" in a:
            attrs = re.sub(r'\s*data-largeurs="[^"]*"', "", attrs)
            pleine = a.get("width", "")
            if 'src="data:' in attrs:
                pass
            elif not pleine.isdigit():
                avis.append(f"largeurs sans width : srcset non écrit pour {src[:60]} (ajouter width=… height=…)")
            else:
                racine, ext = os.path.splitext(src)
                tailles = sorted({int(w) for w in re.findall(r"\d+", a["data-largeurs"]) if 0 < int(w) < int(pleine)})
                for w in tailles:
                    if not re.match(r"(https?:|/)", src) and not (dossier / html.unescape(f"{racine}-{w}{ext}")).is_file():
                        avis.append(f"réduction introuvable : {racine}-{w}{ext}")
                jeu = ", ".join([f"{racine}-{w}{ext} {w}w" for w in tailles] + [f"{src} {pleine}w"])
                attrs += f' srcset="{jeu}"' + ("" if "sizes" in a else f' sizes="{TAILLES_IMAGE}"')
        return f"<img{attrs}>"

    return hors(PROTEGE, corps, lambda t: re.sub(r"<img\b([^>]*?)\s*/?>", un, t))


def moteur_js(pour):
    """bun s'il est installé (il démarre plus vite), sinon node : l'un des deux rend formules et molécules."""
    for nom in ("bun", "node"):
        chemin = shutil.which(nom)
        if chemin:
            return chemin
    sys.exit(f"cassetin : ni bun ni node : il en faut un pour rendre {pour}.")


# taille d'un dessin de molécule : em de texte par unité du dessin (une liaison fait 30 unités, une étiquette d'atome
# 11 pt, soit 14,7 unités : à 0,062 em, l'étiquette fait 0,9 em, comme le texte autour) ; plus petit dans la ligne
MOL_EM, MOL_EM_LIGNE = 0.062, 0.055


# texte collé à une formule ou à une molécule dans la ligne (aucune espace sécable entre eux) : ponctuation, « l’ »…
COLLE = r"([^ \t\n\r<>\x00]+)?"


# RDKit.js (BSD-3-Clause) dessine molécules et réactions : 7,6 Mo, téléchargés au premier usage dans le cache de
# l'utilisateur plutôt qu'embarqués dans le skill, et vérifiés par leur empreinte
RDKIT = ("2026.9.3", {"RDKit_minimal.js": "e6ba26be4e7c14935fade921d7576cb9a4f81741ad7575cc3e69435bf9330ed8",
                      "RDKit_minimal.wasm": "64836395649f16aa1247341f0ec6b2fabb023fd86f2e6a70744559c472e38dfb"})


def rdkit():
    """Dossier de RDKit.js dans le cache (~/.cache/cassetin), rempli au premier usage."""
    import urllib.request
    version, fichiers = RDKIT
    dossier = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "cassetin" / f"rdkit-{version}"
    for nom, empreinte in fichiers.items():
        if (dossier / nom).is_file():
            continue
        adresse = f"https://cdn.jsdelivr.net/npm/@rdkit/rdkit@{version}/dist/{nom}"
        print(f"cassetin : téléchargement de RDKit.js ({nom}), une seule fois", file=sys.stderr)
        try:
            with urllib.request.urlopen(adresse, timeout=120) as r:
                donnees = r.read()
        except OSError as e:
            sys.exit(f"cassetin : RDKit.js (dessin des molécules) n'a pas pu être téléchargé : {e}\n"
                     f"  à la main : {adresse} → {dossier / nom}")
        if hashlib.sha256(donnees).hexdigest() != empreinte:
            sys.exit(f"cassetin : {nom} téléchargé n'a pas l'empreinte attendue ({adresse}) : rien n'est écrit.")
        dossier.mkdir(parents=True, exist_ok=True)
        tmp = dossier / (nom + ".partiel")
        tmp.write_bytes(donnees)
        tmp.replace(dossier / nom)
    return dossier


def molecules(corps):
    """Molécules et réactions dessinées d'après leur SMILES (RDKit.js, au trait, à la couleur du texte) :
    « ::: molecule Légende {#fig-id smiles="…" surligne="SMARTS …"} » → figure numérotée, motifs surlignés chacun à
    une encre ; « ::: reaction Légende {#fig-id smiles="A.B>>C.D"} » → schéma réactionnel (atomes numérotés : chaque
    réactif garde sa couleur dans les produits) ; `SMILES`{.smiles} → dessin dans la ligne (un tableau de monomères,
    par exemple). Rend (corps, [(identifiant ou SMILES, formule brute ou bilan de la réaction), …])."""
    trouvees = []   # (début, fin, demande au moteur, gabarit où poser le SVG, nom au bilan, nom accessible, échelle)
    for m in re.finditer(r'<div\b([^>]*\bclass="(?:[^"]*\s)?(molecule|reaction)(?:\s[^"]*)?"[^>]*)>', corps):
        a = attributs(m.group(1))
        genre = m.group(2)
        fin = fin_balise(corps, m.end(), "div")
        if not fin:
            continue
        smiles = html.unescape(a.get("data-smiles", "")).strip()
        dedans = corps[m.end():fin[0]].strip()
        # le titre vient d'un attribut, que pandoc ne passe pas en typographie française : l'apostrophe, au moins
        titre = (a.get("data-titre") or "").replace("'", "\u2019").replace("&#39;", "\u2019")
        legende = titre or re.sub(r"^<p>(.*)</p>$", r"\1", dedans, flags=re.S)
        if dedans and titre:
            legende += " " + re.sub(r"^<p>(.*)</p>$", r"\1", dedans, flags=re.S)
        autres = " ".join(["reaction"] * (genre == "reaction") + [c for c in a.get("class", "").split() if c != genre])
        ident = f' id="{a["id"]}"' if a.get("id") else ""
        fig = f'<figure{ident} class="molecule{" " + autres if autres else ""}">{{svg}}' + \
              (f"<figcaption>{legende}</figcaption>" if legende else "") + "</figure>"
        demande = {"s": smiles, "r": 1} if genre == "reaction" else \
                  {"s": smiles, "h": html.unescape(a.get("data-surligne", "")).split()}
        trouvees.append((m.start(), fin[1], demande, fig, a.get("id") or smiles, nu(legende) or smiles, MOL_EM))

    figures_mol = [(t[0], t[1]) for t in trouvees]

    def en_ligne(texte, decalage):
        for m in re.finditer(r'<code class="smiles">(.*?)</code>', texte, re.S):
            if any(d <= decalage + m.start() < f for d, f in figures_mol):
                erreurs.append("`SMILES`{.smiles} dans la légende d'une molécule : le sortir de la légende")
                continue
            smiles = html.unescape(m.group(1)).strip()
            trouvees.append((decalage + m.start(), decalage + m.end(), {"s": smiles}, '<span class="molecule-ligne">{svg}</span>',
                             smiles, smiles, MOL_EM_LIGNE))
    fin = 0
    for m in PROTEGE.finditer(corps):
        en_ligne(corps[fin:m.start()], fin)
        fin = m.end()
    en_ligne(corps[fin:], fin)
    if not trouvees:
        return corps, []
    for t in trouvees:
        if not t[2]["s"]:
            genre = "reaction" if t[2].get("r") else "molecule"
            erreurs.append(f"{genre} sans SMILES ({t[4] or 'sans identifiant'}) : ::: {genre} Légende {{smiles=\"…\"}}")
    trouvees = sorted((t for t in trouvees if t[2]["s"]), key=lambda t: t[0])
    if not trouvees:
        return corps, []
    r = subprocess.run([moteur_js("les molécules (RDKit.js)"), str(ASSETS / "rendu-smiles.cjs"), str(rdkit())],
                       input=json.dumps([t[2] for t in trouvees]), capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        sys.exit("cassetin : dessin des molécules impossible : " + r.stderr.strip()[:400])
    rendus, bilan = json.loads(r.stdout), []
    for (debut, fin, demande, gabarit, nom, libelle, echelle), rendu in reversed(list(zip(trouvees, rendus))):
        smiles = demande["s"]
        if "e" in rendu:
            erreurs.append(f"SMILES refusé : {smiles[:70]} → {rendu['e'][:110]}")
            svg = f'<code class="katex-erreur">{html.escape(smiles)}</code>'
        else:
            etiquette = html.escape(f"{libelle} ({rendu['f']})" if libelle != smiles else f"{smiles} ({rendu['f']})", quote=True)
            svg = rendu["s"].replace("<svg ", f'<svg width="{rendu["l"] * echelle:.2f}em" role="img" aria-label="{etiquette}" '
                                     'xmlns="http://www.w3.org/2000/svg" ', 1)
            # une réaction : son bilan atomique, que l'écriture soit voulue incomplète ou fausse
            bilan.append((nom, rendu["f"] + (f" (non équilibrée : {rendu['q']})" if rendu.get("q") else
                                              " (équilibrée)" if "q" in rendu else "")))
        pose = gabarit.replace("{svg}", svg)
        if gabarit.startswith("<span"):
            # comme une formule : la ponctuation qui touche le dessin reste sur sa ligne
            avant, apres = re.search(COLLE + r"$", corps[:debut]).group(1) or "", re.match(COLLE, corps[fin:]).group(1) or ""
            if avant or apres:
                debut, fin, pose = debut - len(avant), fin + len(apres), f'<span class="colle">{avant}{pose}{apres}</span>'
        corps = corps[:debut] + pose + corps[fin:]
    return corps, bilan[::-1]


def formules(page):
    """Rend \\( … \\) et \\[ … \\] avec KaTeX (HTML et MathML). Rend (page, nombre de formules)."""
    trouvees = []

    def reperer(texte):
        def un(m):
            bloc = m.group(1) is not None
            trouvees.append([html.unescape(m.group(1) if bloc else m.group(2)).strip(), bloc])
            return f"\x00{len(trouvees) - 1}\x00"
        return re.sub(r"\\\[(.+?)\\\]|\\\((.+?)\\\)", un, texte, flags=re.S)

    # pandoc enveloppe chaque formule dans <span class="math …"> : l'enveloppe part avant le rendu
    page = re.sub(r'<span class="math (?:inline|display)">(\\[(\[].*?\\[)\]])</span>', r"\1", page, flags=re.S)
    page = hors(PROTEGE_MATH, page, reperer)
    if not trouvees:
        return page, 0
    r = subprocess.run([moteur_js("les formules (KaTeX)"), str(ASSETS / "rendu-math.cjs")], input=json.dumps(trouvees),
                       capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("cassetin : rendu des formules impossible : " + r.stderr.strip()[:400])
    rendus = json.loads(r.stdout)

    def poser(m):
        i = int(m.group(2))
        avant, apres = m.group(1) or "", m.group(3) or ""
        if "e" in rendus[i]:
            erreurs.append(f"formule refusée par KaTeX : {trouvees[i][0][:70]} → {rendus[i]['e'][:110]}")
            return f'{avant}<code class="katex-erreur">{html.escape(trouvees[i][0])}</code>{apres}'
        if trouvees[i][1] or not (avant or apres):
            return avant + rendus[i]["h"] + apres
        # une formule est un bloc insécable pour le navigateur, qui coupe volontiers la ligne juste avant ou juste
        # après : la virgule, le point, la parenthèse ou « l’ » qui la touchent partiraient seuls sur une autre ligne
        h = rendus[i]["h"]
        if apres and h.endswith("</span></span>") and '<span class="base">' in h:
            # la coupure après le dernier terme de la formule suit le style de son parent : on l'enveloppe, pour que
            # la formule garde ses coupures entre ses termes sans pouvoir se détacher de ce qui la suit
            d = h.rfind('<span class="base">')
            h = h[:d] + '<span class="fin">' + h[d:-14] + "</span></span></span>"
        return f'<span class="colle">{avant}{h}{apres}</span>'

    page = re.sub(COLLE + r"\x00(\d+)\x00" + COLLE, poser, page)
    return page, len(trouvees)


class TexteLu(HTMLParser):
    """Texte d'un fragment tel qu'un lecteur d'écran l'entend : une formule par son MathML (sans l'annotation TeX ni le
    rendu visuel, masqué), sans les champs, options, sorties ni boutons."""
    SAUTE = {"annotation", "select", "option", "output", "textarea", "button", "script", "style"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.pile, self.morceaux = [], []

    def handle_starttag(self, tag, attrs):
        if tag not in VIDES:
            cache = tag in self.SAUTE or dict(attrs).get("aria-hidden") == "true"
            self.pile.append(cache or bool(self.pile and self.pile[-1]))

    def handle_endtag(self, tag):
        if tag not in VIDES and self.pile:
            self.pile.pop()

    def handle_data(self, data):
        if not (self.pile and self.pile[-1]):
            self.morceaux.append(data)

    def texte(self):
        # sans les caractères de format (opérateurs invisibles du MathML : application de fonction, produit…)
        texte = "".join(c for c in "".join(self.morceaux) if unicodedata.category(c) != "Cf")
        return re.sub(r"\s+", " ", texte).strip()


def noms_commandes(page):
    """Curseur, liste ou case dont le libellé (<label>) contient une formule : aria-label avec le texte du libellé,
    formules comprises. Les outils d'accessibilité ne comptent pas le MathML dans le nom d'un champ : un libellé fait
    d'une seule formule (\\(k\\), \\(\\mathrm{p}K_a\\)) laisserait le curseur sans nom."""
    def un(m):
        if 'class="katex' not in m.group(2):
            return m.group(0)
        lu = TexteLu()
        lu.feed(m.group(2))
        nom = lu.texte()
        if not nom:
            return m.group(0)

        def champ(c):
            if re.search(r'\baria-label(?:ledby)?=|\btype="(?:hidden|button|submit|reset)"', c.group(2)):
                return c.group(0)
            return f'<{c.group(1)}{c.group(2)} aria-label="{html.escape(nom)}">'
        dedans = re.sub(r"<(input|select|textarea)\b([^>]*?)\s*/?>", champ, m.group(2))
        return f"<label{m.group(1)}>{dedans}</label>"
    return hors(PROTEGE, page, lambda t: re.sub(r"<label\b([^>]*)>(.*?)</label\s*>", un, t, flags=re.S))


# ---------- contrôle ----------

class Controle(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.pile, self.ids, self.cibles, self.classes = [], {}, [], set()
        self.niveau, self.polices, self.scripts_externes, self._classes = 2, set(), False, []
        self.site = False   # mode --assets : la page est servie par un site

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        ligne = self.getpos()[0]
        if a.get("id"):
            if a["id"] in self.ids:
                avis.append(f'identifiant en double : id="{a["id"]}" (lignes {self.ids[a["id"]]} et {ligne} de la sortie)')
            self.ids[a["id"]] = ligne
        self.classes.update((a.get("class") or "").split())
        if tag == "a" and (a.get("href") or "").startswith("#") and len(a["href"]) > 1:
            self.cibles.append(a["href"][1:])
        if any(k.startswith("on") for k in a):
            avis.append(f"attribut d'événement en ligne sur <{tag}> (ligne {ligne}) : bloqué par la politique de sécurité, passer par addEventListener")
        if tag == "script" and a.get("src") and not (self.site and re.match(r"/[^/]", a["src"])):   # un script du site même : permis par 'self'
            self.scripts_externes = True
        if tag == "svg" and "figure" in self.pile and "aria-hidden" not in a and not ("role" in a and ("aria-label" in a or "aria-labelledby" in a)):
            if "katex" not in " ".join(self._classes):
                avis.append(f'schéma SVG sans nom accessible (ligne {ligne}) : role="img" aria-label="…", ou aria-hidden="true" si la légende suffit')
        m = re.fullmatch(r"h([1-6])", tag)
        dedans = self.pile[self.pile.index("main") + 1:] if "main" in self.pile else ["div"]
        if m and not any(t in ("div", "aside", "details", "figure", "li", "td", "nav", "blockquote") for t in dedans):
            n = int(m.group(1))
            if n > self.niveau + 1:
                avis.append(f"saut de niveau de titre : h{self.niveau} puis h{n} (ligne {ligne} de la sortie)")
            self.niveau = n
        if (tag in ("em", "i") and any(t in ("strong", "b") for t in self.pile)
                or tag in ("strong", "b") and any(t in ("em", "i") for t in self.pile)):
            self.polices.add("mlmroman10-bolditalic")
        if tag in ("code", "pre", "kbd", "samp"):
            self.polices.add("newcmmono10-book")
        if tag not in VIDES:
            self.pile.append(tag)
            self._classes.append(a.get("class") or "")

    def handle_endtag(self, tag):
        if tag in VIDES:
            return
        if tag not in self.pile:
            avis.append(f"</{tag}> sans ouverture (ligne {self.getpos()[0]} de la sortie)")
            return
        while self.pile:
            t = self.pile.pop()
            self._classes.pop()
            if t == tag:
                break
            if t not in FERMETURE_LIBRE:
                avis.append(f"<{t}> non fermé avant </{tag}> (ligne {self.getpos()[0]} de la sortie)")

    def bilan(self):
        for t in self.pile:
            if t not in FERMETURE_LIBRE and t not in ("html", "body"):
                avis.append(f"<{t}> jamais fermé")
        for c in dict.fromkeys(self.cibles):
            if c not in self.ids:
                avis.append(f"lien interne sans cible : #{c}")


# ---------- styles, polices, scripts ----------

def decouper(texte):
    """Blocs « /*@ nom | motif */ » d'un fichier de styles ou de script : liste (nom, motif, contenu)."""
    blocs, parties = [], re.split(r"/\*@\s*([\w-]+)\s*(?:\|\s*(.*?))?\s*\*/", texte)
    for i in range(1, len(parties), 3):
        blocs.append((parties[i], parties[i + 1], parties[i + 2]))
    return blocs


def minifier(css):
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    morceaux = re.split(r'("(?:[^"\\]|\\.)*")', css)
    for i in range(0, len(morceaux), 2):
        m = re.sub(r"\s+", " ", morceaux[i])
        m = re.sub(r"\s*([{};,])\s*", r"\1", m)
        morceaux[i] = re.sub(r":\s+", ":", m).replace(";}", "}")
    return "".join(morceaux).strip()


def plages(valeur):
    """unicode-range « U+0000-00FF, U+0131, U+25?? » → [(0, 255), (305, 305), (9472, 9727)]."""
    r = []
    for p in valeur.split(","):
        m = re.fullmatch(r"\s*U\+([0-9A-Fa-f?]+)(?:-([0-9A-Fa-f]+))?\s*", p)
        if m:
            debut = int(m.group(1).replace("?", "0"), 16)
            fin = int(m.group(2), 16) if m.group(2) else int(m.group(1).replace("?", "F"), 16)
            r.append((debut, fin))
    return r


def styles(corps, mode, utiles, caracteres=frozenset()):
    """Feuille de la page : blocs utiles, polices embarquées (seules celles que la page emploie). Chaque police est
    coupée en une base et un complément (polices.py) : une page qui n'a aucun caractère du complément n'embarque que la
    base ; sinon, la police entière (plus légère que les deux parts réunies)."""
    garde, rares = [], {ord(c) for c in caracteres if ord(c) > 0xFF}
    for nom, motif, contenu in decouper("\n".join((ASSETS / f).read_text(encoding="utf-8") for f in FEUILLES)):
        if nom == "polices":
            entieres = set()
            for m in re.finditer(r'url\("polices/([\w-]+)-ext\.woff2"\)[^}]*unicode-range:\s*([^;}]+)', contenu):
                if any(a <= c <= b for c in rares for a, b in plages(m.group(2))):
                    entieres.add(m.group(1))

            def face(m):
                fichier = re.search(r'url\("polices/([\w-]+)\.woff2"\)', m.group(0))
                if not fichier:
                    return m.group(0)
                nomf = fichier.group(1)
                famille, part = re.fullmatch(r"(.*?)(?:-(base|ext))?", nomf).groups()
                if mode == "locales":
                    # la police installée a tous ses caractères : une face par fonte, sans plage
                    if part == "ext":
                        return ""
                    regle = re.sub(r"\s*unicode-range:[^;}]*;?", "", m.group(0))
                    return regle.replace(f'url("polices/{nomf}.woff2") format("woff2")', f'local("{LOCALES[famille]}")')
                if famille not in utiles or part == "ext":
                    return ""
                regle, source = m.group(0), nomf
                if famille in entieres:
                    regle, source = re.sub(r"\s*unicode-range:[^;}]*;?", "", regle), famille
                donnees = base64.b64encode((ASSETS / "polices" / f"{source}.woff2").read_bytes()).decode()
                return regle.replace(f'url("polices/{nomf}.woff2")', f'url("data:font/woff2;base64,{donnees}")')
            garde.append(re.sub(r"@font-face\s*\{[^}]*\}", face, contenu))
        elif not motif or re.search(motif, corps):
            garde.append(contenu)
    return minifier("\n".join(garde))


def katex_css(corps, large=False):
    """Règles de KaTeX et seules polices que les formules de la page emploient (large : aussi celles que des formules
    écrites à l'exécution, par Cours.tex, peuvent demander)."""
    css = (ASSETS / "katex.css").read_text(encoding="utf-8")
    faces = re.findall(r"@font-face\{[^}]*\}", css)
    regles = re.sub(r"@font-face\{[^}]*\}", "", css)
    classes = set(" ".join(re.findall(r'class="([^"]*)"', corps)).split())
    familles, gras, italique = {"KaTeX_Main", "KaTeX_Math"}, large, large
    if large:
        familles |= {"KaTeX_AMS", "KaTeX_Size1", "KaTeX_Size2", "KaTeX_Size3", "KaTeX_Size4", "KaTeX_Caligraphic"}
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", regles):
        selecteurs, decl = m.group(1), m.group(2)
        applique = any(all(c in classes for c in re.findall(r"\.([\w-]+)", s) if c != "katex") and "." in s
                       for s in selecteurs.split(","))
        if not applique:
            continue
        for f in re.findall(r"font-family:\s*\"?(KaTeX_\w+)", decl):
            familles.add(f)
        gras = gras or bool(re.search(r"font-weight:\s*(700|bold)", decl))
        italique = italique or "font-style:italic" in decl.replace(" ", "")
    garde = []
    for f in faces:
        famille = re.search(r'font-family:\s*"?(KaTeX_\w+)', f).group(1)
        if famille not in familles:
            continue
        est_gras, est_ital = "font-weight:700" in f, "font-style:italic" in f
        seule_italique = famille == "KaTeX_Math"
        if (est_gras and not gras) or (est_ital and not italique and not seule_italique):
            continue
        garde.append(f)
    return "".join(garde) + regles


def scripts(corps):
    garde = [c for _, motif, c in decouper((ASSETS / "cassetin.js").read_text(encoding="utf-8")) if not motif or re.search(motif, corps)]
    return "\n".join(c.strip() for c in garde)


def date_lisible(valeur, lang):
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", valeur)
    if not m:
        return html.escape(valeur)
    a, mo, j = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if lang == "en":
        texte = f"{MONTHS[mo - 1]} {j}, {a}"
    else:
        texte = f"{'1er' if j == 1 else j} {MOIS[mo - 1]} {a}"
    return f'<time datetime="{valeur}">{texte}</time>'


# ---------- assemblage ----------

def niveau_priorite(valeur):
    """« priorite: 3 — raison » → (3, "raison") ; (0, "") sans niveau lisible."""
    m = re.match(r"\s*([123])\b\s*(?:[—–:|-]\s*)?(.*)$", valeur or "")
    if not m:
        return 0, ""
    raison = m.group(2).strip()
    if raison:
        raison = raison[0].upper() + raison[1:] + ("" if re.search(r"[.!?…]$", raison) else ".")
    return int(m.group(1)), raison


def encre_par_defaut(nom):
    return ENCRES[int(hashlib.sha256(nom.encode()).hexdigest(), 16) % len(ENCRES)]


def sans_code(html_):
    """Le HTML sans le texte des <code> et <pre> (balises gardées) : ce qui est cité en exemple ne déclenche rien."""
    return re.sub(r"(<(code|pre)\b[^>]*>).*?(</\2\s*>)", r"\1\3", html_, flags=re.S)


def nom_sortie(src):
    return src.with_name(re.sub(r"\.(tx|src)$", "", src.stem) + ".html") if src.suffix.lower() in (".html", ".htm") else src.with_suffix(".html")


def cours_de(src):
    """Le cours d'une source : son dossier a un index.md (ou index.tx.html) dont l'en-tête porte « cours: ». Rend None
    ou { nom, cle, index (en-tête), fichier_index, chapitres: [{ f, n, titre }] }, chapitres dans l'ordre des noms de
    fichier : les sources du dossier dont l'en-tête porte « chapitre: »."""
    if src is None:
        return None
    dossier = src.resolve().parent
    idx = next((dossier / n for n in ("index.md", "index.tx.html") if (dossier / n).is_file()), None)
    if idx is None:
        return None
    texte_index = idx.read_text(encoding="utf-8")
    mi = entete(texte_index)[0]
    if not mi.get("cours"):
        return None
    chapitres = []
    for f in sorted(dossier.iterdir()):
        if f == idx or not (f.suffix.lower() == ".md" or f.name.lower().endswith((".tx.html", ".src.html"))):
            continue
        m = entete(f.read_text(encoding="utf-8"))[0]
        if m.get("chapitre"):
            chapitres.append({"f": nom_sortie(f).name, "n": m["chapitre"], "titre": m.get("titre") or f.stem,
                              "prio": niveau_priorite(m.get("priorite", ""))[0]})
    return {"nom": mi["cours"], "cle": mi.get("cle") or f"tx:{slug(mi['cours'])}:", "index": mi,
            "fichier_index": nom_sortie(idx).name, "chapitres": chapitres, "source_index": texte_index}


def lien_cours(f, cours, assets):
    """Adresse d'une page du cours vue d'une autre : le nom du fichier ; sur un site (--assets), sans « .html » (pas de
    redirection à chaque clic là où les adresses sont sans extension) et depuis la racine du site quand l'accueil du
    cours donne son adresse (url:), pour valoir avec ou sans barre finale."""
    if not assets:
        return f
    nom, accueil = re.sub(r"\.html?$", "", f), f == cours["fichier_index"]
    if cours["index"].get("url"):
        racine = urlparse(cours["index"]["url"]).path.rstrip("/")
        return (racine or "/") if accueil else f"{racine}/{nom}"
    return "./" if accueil else nom


def construire(meta, corps, dossier, options, cours=None, page_nom="page.html"):
    lang = meta.get("lang", "fr")[:2].lower()
    T = TEXTES.get(lang, TEXTES["en"])
    e = html.escape
    assets = (options.assets or meta.get("assets") or "").rstrip("/")

    # surtitre : aucun par défaut ; le texte écrit dans l'en-tête, ou « surtitre: oui » dans un cours (sur l'accueil, pour
    # tous ses chapitres) : « Cours · Chapitre 3 »
    oui = lambda v: (v or "").strip().lower() in ("oui", "yes", "true")
    surtitre = meta.get("surtitre", "").strip()
    surtitre_cours = bool(cours) and (oui(surtitre) or (not surtitre and oui(cours["index"].get("surtitre"))))
    if oui(surtitre) or surtitre.lower() in ("non", "no", "false"):
        meta = dict(meta, surtitre="")

    # titre : en-tête, sinon l'unique h1 du corps ; plusieurs h1 → tous les titres descendent d'un niveau
    h1 = re.findall(r"<h1\b[^>]*>(.*?)</h1\s*>", corps, re.S)
    titre_html = e(meta["titre"]) if meta.get("titre") else None
    if titre_html is None and len(h1) == 1:
        titre_html = h1[0].strip()
        corps = re.sub(r"<h1\b[^>]*>.*?</h1\s*>", "", corps, count=1, flags=re.S)
        h1 = []
    if h1:
        corps = hors(PROTEGE, corps, lambda t: re.sub(r"<(/?)h([1-5])\b", lambda m: f"<{m.group(1)}h{int(m.group(2)) + 1}", t))
    if titre_html is None:
        titre_html = "Sans titre"
        avis.append("pas de titre : ajouter « titre: … » dans l'en-tête de la source")
    titre_nu = nu(titre_html)
    if lang == "fr" and meta.get("titre"):   # « Nom : suite » : le deux-points ne commence jamais une ligne
        titre_html = espaces_fines(titre_html)
    corps, bloc_icone = couverture.extraire_bloc(corps, "icone")
    # fond animé (bloc « ::: fond », sur demande) : un SVG au trait, posé derrière le titre à l'encre de la page
    corps, bloc_fond = couverture.extraire_bloc(corps, "fond")
    fond = re.search(r"<svg\b.*?</svg>", bloc_fond or "", re.S)
    if bloc_fond is not None and not fond:
        avis.append("bloc « ::: fond » sans SVG : y écrire un seul <svg viewBox=\"0 0 200 200\">")
    brut = corps
    # encre : celle de l'en-tête, sinon une encre tirée du titre (du nom du cours) ; « tirage: non » : page grise
    tirage, encre_auto = meta.get("tirage", "").strip(), False
    if tirage.lower() in ("non", "no", "aucun", "none"):
        tirage = ""
    elif not tirage:
        tirage, encre_auto = encre_par_defaut(cours["nom"] if cours else titre_nu), True
    # deux encres, « tirage: #clair #sombre » : la seconde vaut en thème sombre (favicon et couverture gardent la première)
    tirage_sombre = ""
    deux = re.fullmatch(r"(#[0-9a-fA-F]{3,8})[\s,/]+(#[0-9a-fA-F]{3,8})", tirage)
    if deux:
        tirage, tirage_sombre = deux.groups()

    corps, mols = molecules(corps)
    corps = graphique.poser(corps, lang, tirage, avis, erreurs, fin_balise, attributs)
    corps = blocs_titres(corps, T)
    if lang == "fr":
        corps = espaces_fines(corps)
    corps, plan, etiquettes = titres(corps, meta)
    corps = niveaux_blocs(corps, plan)
    corps = figures_tableaux(corps, T, etiquettes)
    corps = renvois(corps, etiquettes)
    # bibliographie (« biblio: refs.json ») : citations liées à leur entrée, liste écrite dans « ::: bibliographie »
    corps = biblio.poser(corps, meta, dossier, lang, avis)
    # la ponctuation qui suit une citation reste sur sa ligne : la boîte est un bloc en ligne, après lequel le
    # navigateur s'autorisait une coupure, d'où un point seul en début de ligne
    corps = re.sub(r'(<span class="src">(?:(?!</span>).)*</span>)((?:&nbsp;|&#160;|&#8239;|&#x202f;|[\u00a0\u202f ])?[;:!?»]|[.,)…])',
                   r'<span class="src-colle">\1\2</span>', corps, flags=re.S)
    corps = largeurs_blocs(corps)
    corps = sections_repliees(corps)
    corps = images(corps, dossier, options.images != "liees")
    # couverture (sur demande seulement) : module à part, à l'encre de la page (la sienne si la page est grise)
    couv = couverture.preparer(dict(meta, tirage=tirage), corps, plan, lang, avis, brut)
    if couv:
        corps = couv["corps"]

    # priorités : encadré du chapitre (niveau et raison de l'en-tête ; cassetin.js y ajoute ce qui est ★★★ et les réserves)
    niveau, raison = niveau_priorite(meta.get("priorite", ""))
    if niveau:
        epreuve = meta.get("epreuve", "").strip()
        titre_enc = T["prio_pour"] + " " + e(epreuve) if epreuve else T["prio_titre"]
        enc = (f'<div class="priorites" data-niveau="{niveau}"><p class="bloc-titre">{titre_enc}.</p>'
               f'<p>{T["ce_chap"]} : <span class="prio p{niveau}" title="{T["prio_mot"]} : {T["niveaux"][niveau]}">{"★" * niveau}</span> '
               f'{T["niveaux"][niveau]}.{" " + e(raison) if raison else ""}</p></div>\n')
        tete_retenir = re.match(r'\s*<div class="retenir"[^>]*>', corps)
        fin = fin_balise(corps, tete_retenir.end(), "div") if tete_retenir else None
        corps = corps[:fin[1]] + "\n" + enc + corps[fin[1]:] if fin else enc + corps
    elif meta.get("priorite"):
        avis.append("priorite : attendre « priorite: 3 » (1, 2 ou 3), suivi si on veut d'un tiret et de la raison")

    # cours : liste des chapitres sur l'accueil, navigation de chapitre en chapitre en bas des pages
    chapitre = meta.get("chapitre", "").strip()
    if cours:
        suite = [{"f": cours["fichier_index"], "n": "", "titre": e(T["accueil"])}] + [
            {"f": c["f"], "n": c["n"], "titre": e(c["titre"]), "prio": c.get("prio", 0)} for c in cours["chapitres"]]
        adresse = lambda f: e(lien_cours(f, cours, assets))
        if assets:
            # liens de la source vers une page du cours (« 01-cinetique.html#jouet ») : même adresse que la navigation
            noms = {c["f"] for c in suite}
            corps = re.sub(r'href="([^"#?/:]+)(#[^"]*)?"',
                           lambda m: f'href="{adresse(m.group(1))}{m.group(2) or ""}"' if m.group(1) in noms else m.group(0), corps)
        if page_nom == cours["fichier_index"]:
            etoiles = lambda n: (f' <span class="prio p{n}" title="{T["prio_mot"]} : {T["niveaux"][n]}">{"★" * n}</span>' if n else "")
            liste = "".join(f'<li><span class="n">{e(c["n"])}</span><a href="{adresse(c["f"])}">{c["titre"]}</a>'
                            f'{etoiles(c["prio"])}</li>' for c in suite[1:])
            liste = f'<ol class="chapitres">{liste}</ol>' if liste else ""
            if not liste:
                avis.append("cours sans chapitre : les sources voisines doivent porter « chapitre: n » dans leur en-tête")
            place = re.search(r'<div class="chapitres">\s*</div>', corps)
            corps = corps[:place.start()] + liste + corps[place.end():] if place else corps + "\n" + liste
        i = next((k for k, c in enumerate(suite) if c["f"] == page_nom), None)
        if i is not None and len(suite) > 1:
            lien = lambda c: f'{e(c["n"])}. {c["titre"]}' if c["n"] else c["titre"]
            nav_bas = ""
            if i > 0:
                nav_bas += f'<a class="prec" href="{adresse(suite[i - 1]["f"])}"><small>{T["prec"]}</small>{lien(suite[i - 1])}</a>'
            if i > 1:
                nav_bas += f'<a class="maison" href="{adresse(suite[0]["f"])}">{suite[0]["titre"]}</a>'
            if i + 1 < len(suite):
                nav_bas += f'<a class="suiv" href="{adresse(suite[i + 1]["f"])}"><small>{T["suiv"]}</small>{lien(suite[i + 1])}</a>'
            corps += f'\n<nav class="pied-nav" aria-label="{T["chapitre"]}s">{nav_bas}</nav>'
        elif i is None:
            avis.append(f"page hors de la suite du cours : construire « {page_nom} » sous le nom de sa source")

    # plan
    # sommaire affiché par défaut dès deux titres (sections ou sous-sections) ; « plan: non » l'ôte, « plan: oui » le force
    voulu = meta.get("plan", "auto").strip().lower()
    # « plan: pdf » : comme « oui », et le sommaire s'imprime aussi (sinon il est masqué sur papier)
    papier = voulu in ("pdf", "papier", "imprime", "imprimé", "print")
    # « plan: ligne » : pages courtes ; les sections en une ligne de liens sous le titre, à la place du sommaire latéral
    nav = nav_ligne = ""
    if voulu in ("ligne", "line"):
        sections = [(i, re.sub(r'<span class="num">.*?</span>|<sup\b.*?</sup>|</?a\b[^>]*>', "", x, flags=re.S).strip()) for n, i, x in plan if n == 2]
        # « ## Titre long {court="Titre"} » : le nom court, dans la ligne seulement
        courts = {i: m.group(1) for i, _ in sections if (m := re.search(rf'<h2\b(?=[^>]*\bid="{re.escape(i)}")[^>]*\bdata-court="([^"]*)"', corps))}
        sections = [(i, courts.get(i, x)) for i, x in sections]
        if sections:
            nav_ligne = (f'<nav class="sommaire-ligne" aria-label="{T["plan"]}"><ul>'
                         + "".join(f'<li><a href="#{i}">{x}</a></li>' for i, x in sections) + "</ul></nav>")
        if len(sections) > 9:
            avis.append(f"« plan: ligne » avec {len(sections)} sections : au-delà de neuf, le sommaire latéral (sans « plan: ») se lit mieux")
    elif voulu in ("oui", "yes") or papier or (voulu not in ("non", "no") and len(plan) >= 2):
        lignes, ouvert = [], False
        for niveau, ident, texte in plan:
            texte = re.sub(r"<a\b[^>]*>(.*?)</a>", r"\1", texte, flags=re.S)
            if niveau == 2:
                lignes.append(("</ol></li>" if ouvert else "</li>" if lignes else "") + f'<li><a href="#{ident}">{texte}</a>')
                ouvert = False
            else:
                lignes.append(("" if ouvert else "<ol>") + f'<li><a href="#{ident}">{texte}</a></li>')
                ouvert = True
        if lignes:
            lignes.append("</ol></li>" if ouvert else "</li>")
            nav = (f'<nav class="plan{" papier" if papier else ""}" id="plan" aria-labelledby="plan-titre"><p class="plan-titre" id="plan-titre">{T["plan"]}</p>'
                   f'<ol>{"".join(lignes)}</ol></nav>\n')

    # bloc de titre
    marque = meta.get("marque", "").strip()
    if marque.lower() in ("non", "no", "false"):
        marque = ""
    lettrine = meta.get("lettrine", "") or chapitre
    if lettrine.lower() in ("non", "no", "false") or marque:
        lettrine = ""
    elif not lettrine:
        lettrine = couverture.premiere_lettre(titre_nu, lang)
    tete = ['<header class="titre">']
    if fond:
        tete.append(f'<div class="fond" aria-hidden="true">{fond.group(0)}</div>')
    if lettrine:
        tete.append(f'<span class="lettrine" aria-hidden="true">{e(lettrine)}</span>')
    if surtitre_cours and chapitre:
        tete.append(f'<p class="surtitre"><a href="{e(lien_cours(cours["fichier_index"], cours, assets))}">{e(cours["nom"])}</a> · {T["chapitre"]} {e(chapitre)}</p>')
    elif meta.get("surtitre"):
        tete.append(f'<p class="surtitre">{e(meta["surtitre"])}</p>')
    if marque:
        # titre-marque : le mot imprimé deux fois (l'encre, puis le tirage décalé), la bande inclinée, la suite du titre
        mot, sep, suite = (re.split(r"(\s:\s|:\s)", titre_html, maxsplit=1) + ["", ""])[:3]   # « Nom : suite », ou « Name: rest » en anglais
        bande = "" if marque.lower() in ("oui", "yes", "true") else f'<span class="bande" aria-hidden="true">{e(marque)}</span>'
        h1 = (f'<span class="marque"><span class="mot" data-mot="{e(nu(mot).lower())}"><span>{mot}</span></span>{bande}</span>'
              + (f'<span class="sr"> : </span><span class="suite">{suite[:1].upper() + suite[1:]}</span>' if sep else ""))
        tete.append(f'<h1 class="a-marque">{h1}</h1>')
    else:
        tete.append(f"<h1>{titre_html}</h1>")
    if meta.get("soustitre"):
        st = e(meta["soustitre"])
        tete.append(f'<p class="soustitre">{espaces_fines(st) if lang == "fr" else st}</p>')
    ligne, style_ia, fin_ia, metas_ia = [e(meta["auteur"])] if meta.get("auteur") else [], "", "", []
    if (mode_ia := meta.get("ia", "non").lower()) not in ("non", "no", ""):
        try:
            mode_ia = ia.verifier(mode_ia)
        except ValueError as x:
            erreurs.append(str(x))
        else:
            if not meta.get("auteur"):
                avis.append("« ia: » sans « auteur: » : le badge a besoin d'un nom (Claude Opus 5.6…)")
            else:
                mention, style_ia = ia.badge(mode_ia, meta["auteur"])
                ligne = [mention]
                fin_ia = ia.colophon(mode_ia, meta["auteur"], lang, meta.get("ia-detail", "")) + "\n"
                metas_ia = ia.metas(mode_ia, meta["auteur"], titre_nu, meta.get("url", ""))
    if meta.get("date"):
        ligne.append(date_lisible(meta["date"], lang))
    if ligne:
        tete.append(f'<p class="meta">{" · ".join(ligne)}</p>{style_ia}')
    if nav_ligne:
        tete.append(nav_ligne)
    tete.append("</header>")
    pied = f'<footer class="pied"><p>{e(meta["pied"])}</p></footer>\n' if meta.get("pied") else ""

    bouton_plan = (f'<button class="plan-bouton" type="button" aria-expanded="true" aria-controls="plan" aria-label="{T["bplan"]}" '
                   f'title="{T["bplan"]}">{LISTE}</button>') if nav else ""
    # actions de l'en-tête, seulement si la page a de quoi : replis, QCM et jouets, priorités
    actions, vu = [], sans_code(corps)
    if re.search(r"<details\b", vu):
        actions.append(("deplier", T["deplier"], DEPLIER))
    if re.search(r'class="(?:[^"]*\s)?(?:qcm|qnum|jouet)\b', vu):
        actions.append(("reinit", T["reinit"], REINIT))
    if "data-prio=" in vu:
        actions.append(("prio", T["prio"], ETOILE))
    boutons = "".join(f'<button class="action" type="button" data-action="{a}" aria-label="{t}" title="{t}">{i}</button>'
                      for a, t, i in actions)
    if actions:
        boutons += '<span class="statut sr" role="status" aria-live="polite"></span>'
    avertissement = meta.get("avertissement", "").strip()
    bandeau = ""
    if avertissement:
        texte = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", e(avertissement))
        bandeau = (f'<aside class="avertissement" aria-label="{T["avert"]}"><div class="avert-corps"><p>{texte}</p></div>'
                   f'<button type="button" class="avert-ok">{T["compris"]}</button></aside>\n')
    # « entete: oui » (ou un texte) : titre courant à gauche et numéro à droite en haut des pages imprimées, sur un
    # filet, comme \pagestyle{headings} ; ni l'un ni l'autre sur la couverture. La marge sous les boîtes de marge
    # sépare le filet du texte (sans elle, il touche la première ligne)
    entete_pdf = ""
    valeur_entete = meta.get("entete", "").strip()
    if valeur_entete and valeur_entete.lower() not in ("non", "no", "false"):
        texte = (meta.get("court") or titre_nu) if valeur_entete.lower() in ("oui", "yes", "true") else valeur_entete
        texte = texte.replace("\\", "\\\\").replace('"', '\\"').replace("<", "\\3c ")
        boite = ('font:400 8.5pt "TX Sans","Latin Modern Sans",Arial,sans-serif;color:#595959;vertical-align:bottom;'
                 'padding-bottom:1.6mm;border-bottom:.5pt solid #b5b5b5;margin-bottom:5mm')
        entete_pdf = (f'<style>@page{{@top-left{{content:"{texte}";{boite}}}@top-center{{content:"";{boite}}}'
                      f'@top-right{{content:counter(page);{boite}}}@bottom-center{{content:none}}}}'
                      '@page couverture{@top-left{content:none;border:0}@top-center{content:none;border:0}'
                      '@top-right{content:none;border:0}}</style>\n')
    page = (
        entete_pdf +
        f'<a class="evite" href="#contenu">{T["evite"]}</a>\n'
        + bandeau +
        f'<div class="page{" a-plan" if nav else ""}">\n'
        f'<div class="tete premiere"><span class="courant"></span>'
        f'<span class="outils">{boutons}{bouton_plan}'
        f'<button class="theme" type="button" aria-label="{T["theme"]}" title="{T["theme"]}">{AUTO}</button></span>'
        f'<span class="filet" aria-hidden="true"></span></div>\n'
        + (couv["html"] if couv else "") + "\n".join(tete) + "\n" + nav
        + f'<main id="contenu" tabindex="-1">\n{corps.strip()}\n</main>\n{fin_ia}{pied}</div>'
    )
    # caractères du texte (sans formules ni styles) : le complément d'une police n'est embarqué que si l'un d'eux est
    # dans sa plage
    texte = re.sub(r"<style\b[^>]*>.*?</style\s*>", " ", page, flags=re.S | re.I)
    texte = re.sub(r"\\\[.+?\\\]|\\\(.+?\\\)", " ", texte, flags=re.S)
    caracteres = frozenset(html.unescape(re.sub(r"<[^>]+>", " ", texte)))
    page, n_formules = formules(page)
    page = noms_commandes(page)

    controle = Controle()
    controle.site = bool(assets)
    controle.feed(page)
    controle.bilan()

    # styles, polices, scripts
    mode = options.polices or meta.get("polices") or "embarquees"
    garde_couv = "couv-garde" in page
    utiles = (set(TOUJOURS) | controle.polices | ({"texgyrechorus-mediumitalic"} if lettrine or garde_couv else set())
              | ({"mlmroman10-bolditalic"} if 'class="marque"' in page else set()))
    motifs = sans_code(page)
    js = scripts(motifs)
    amorce = ('try{var t=localStorage.getItem("tx-theme");if(t==="light"||t==="dark")document.documentElement.dataset.theme=t;'
              'if(localStorage.getItem("tx-plan")!=="1")document.documentElement.classList.add("sans-plan")}'
              'catch(e){document.documentElement.classList.add("sans-plan")}'
              'document.documentElement.classList.add("js")')
    # jouets : boîte à outils (Cours.) ; KaTeX dans la page seulement pour des formules écrites à l'exécution
    outils = bool(re.search(r"\bCours\.", motifs))
    katex_direct = bool(re.search(r"\bCours\.(?:tex|renderMath|ecrireTexte)\b", motifs))
    if outils:
        amorce = AMORCE_COURS + amorce
    if meta.get("avertissement", "").strip():
        amorce += (';try{var r=document.documentElement;if(localStorage.getItem(r.dataset.cle+"avertissement")==="1")'
                   'r.classList.add("avert-lu")}catch(e){}')
    kjs = ""
    if assets:
        # base (latin-1 et ponctuation) des deux polices du premier écran ; le complément se charge à la demande
        liens = "".join(f'<link rel="preload" href="{assets}/polices/{f}-base.woff2" as="font" type="font/woff2" crossorigin>\n'
                        for f in ("mlmroman10-regular", "newcmsans10-bold"))
        if n_formules or outils:
            liens += f'<link rel="stylesheet" href="{assets}/katex.css">\n'
        liens += f'<link rel="stylesheet" href="{assets}/cassetin.css">\n'
        # sur un site : atelier.js (thème commun à tout le site, mesure d'audience) passe avant le premier rendu
        liens += f'<script src="{assets}/atelier.js"></script>\n'
        bloc_styles = liens
        bloc_script = (f'<script src="{assets}/katex.min.js" defer></script>\n' if katex_direct else "") + \
            f'<script src="{assets}/cassetin.js" defer></script>'
    else:
        css = (katex_css(page, katex_direct) if n_formules or outils else "") + styles(motifs, mode, utiles, caracteres)
        kjs = (ASSETS / "katex.min.js").read_text(encoding="utf-8") if katex_direct else ""
        bloc_styles = f"<style>{css}</style>\n"
        bloc_script = (f"<script>{kjs}</script>\n" if kjs else "") + f"<script>\n{js}\n</script>"

    # politique de sécurité : scripts de la page par empreinte, rien d'autre que la page elle-même et des images https
    csp = ""
    if meta.get("csp", "oui") != "non":
        if controle.scripts_externes:
            avis.append("script externe (src=…) : politique de sécurité non posée ; embarquer le script ou assumer « csp: non »")
        else:
            en_ligne = [amorce] + re.findall(r"<script\b(?![^>]*\bsrc=)[^>]*>(.*?)</script>", page, re.S)
            if not assets:
                en_ligne.append(f"\n{js}\n")
            if kjs:
                en_ligne.append(kjs)
            empreintes = " ".join("'sha256-" + base64.b64encode(hashlib.sha256(s.encode()).digest()).decode() + "'" for s in en_ligne)
            soi = " 'self'" if assets else ""
            regles = (f"default-src 'none'; script-src {empreintes}{soi}; style-src 'unsafe-inline'{soi}; "
                      f"img-src 'self' data: https:; font-src 'self' data:; media-src 'self' data: https:; frame-src https:; "
                      + ("connect-src 'self'; " if assets else "") + "base-uri 'none'; form-action 'none'")
            csp = f'<meta http-equiv="Content-Security-Policy" content="{regles}">\n'

    # titre d'onglet : « onglet: » s'il est dit ; un chapitre : « Chapitre 2 · Titre court — Cours » ; l'accueil d'un
    # cours : son titre, suivi du nom du cours s'il en diffère ; une page : son titre court s'il existe. og:title dit la
    # même chose avec le titre entier (ou « onglet: » s'il est dit).
    court_nu = (meta.get("court") or "").strip() or titre_nu
    if meta.get("onglet", "").strip():
        onglet = og_titre = meta["onglet"].strip()
    elif cours and chapitre:
        onglet = f'{T["chapitre"]} {chapitre} · {court_nu} — {cours["nom"]}'
        og_titre = f'{T["chapitre"]} {chapitre} · {titre_nu} — {cours["nom"]}'
    elif cours and page_nom == cours["fichier_index"]:
        onglet = og_titre = cours["nom"]
        if titre_nu != cours["nom"]:
            onglet, og_titre = f'{court_nu} — {cours["nom"]}', f'{titre_nu} — {cours["nom"]}'
    else:
        onglet, og_titre = court_nu, titre_nu
    # favicon : celui de l'accueil pour tout un cours (sauf « icone: » propre au chapitre), sinon celui de la page
    if cours and page_nom != cours["fichier_index"] and "icone" not in meta.get("_propres", ()):
        mi = cours["index"]
        encre_i = mi.get("tirage", "").strip()
        encre_i = "" if encre_i.lower() in ("non", "no", "aucun", "none") else encre_i or encre_par_defaut(cours["nom"])
        fav = icone.choisir(mi, encre_i, cours.get("source_index", ""), lang)
    else:
        source = meta.get("_source", "")
        if bloc_icone and not icone.bloc(source):
            source += '\n<div class="icone">' + bloc_icone + "</div>"
        fav = icone.choisir(meta, tirage, source, lang)
    avis.extend(fav.get("avis", []))
    liens_icone = []
    if fav.get("adresse"):
        liens_icone.append(f'<link rel="icon" href="{e(fav["adresse"])}">')
    elif fav.get("svg"):
        if fav.get("png"):
            liens_icone.append(f'<link rel="icon" type="image/png" sizes="32x32" href="{icone.uri_png(fav["png"](32))}">')
        liens_icone.append(f'<link rel="icon" type="image/svg+xml" href="{icone.uri_svg(fav["svg"])}">')
        if meta.get("url") and fav.get("png"):
            liens_icone.append(f'<link rel="apple-touch-icon" href="{icone.uri_png(fav["png"](180, True))}">')

    description = meta.get("description", "")
    if not description:
        avis.append("pas de description : ajouter « description: … » (une phrase, pour les moteurs et les aperçus de lien)")
    tetiere = [
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{e(onglet)}</title>",
        csp.strip(),
        '<meta name="color-scheme" content="light dark">',
        '<meta name="text-scale" content="scale">',
        '<meta name="theme-color" content="#f9fafb" media="(prefers-color-scheme: light)">',
        '<meta name="theme-color" content="#292929" media="(prefers-color-scheme: dark)">',
        f'<meta name="description" content="{e(description)}">' if description else "",
        f'<meta name="author" content="{e(meta["auteur"])}">' if meta.get("auteur") else "",
        *metas_ia,
        '<meta name="robots" content="noindex, nofollow">' if meta.get("prive", "non") == "oui" else "",
        '<meta name="generator" content="cassetin">',
    ]
    if meta.get("url"):
        tetiere += [f'<link rel="canonical" href="{e(meta["url"])}">', '<meta property="og:type" content="article">',
                    f'<meta property="og:title" content="{e(og_titre)}">', f'<meta property="og:url" content="{e(meta["url"])}">']
        if cours:
            tetiere.append(f'<meta property="og:site_name" content="{e(cours["nom"])}">')
        tetiere.append(f'<meta name="apple-mobile-web-app-title" content="{e(court_nu if not cours else cours["nom"])}">')
        if description:
            tetiere.append(f'<meta property="og:description" content="{e(description)}">')
        if meta.get("image"):
            tetiere.append(f'<meta property="og:image" content="{e(meta["image"])}">')
            if meta.get("_apercu"):
                tetiere += ['<meta property="og:image:width" content="1200">', '<meta property="og:image:height" content="630">']
            tetiere.append('<meta name="twitter:card" content="summary_large_image">')
    versions = [(c.strip(), a.strip()) for c, _, a in (p.partition("=") for p in meta.get("langues", "").split(",") if p.strip())]
    # x-default : la première version citée (le français, sur le site), si l'en-tête n'en nomme pas
    if versions and not any(c == "x-default" for c, _ in versions):
        versions.append(("x-default", versions[0][1]))
    for code, adresse in versions:
        tetiere.append(f'<link rel="alternate" hreflang="{e(code)}" href="{e(adresse)}">')
    tetiere += liens_icone
    densite = ' data-densite="compacte"' if meta.get("densite", "").startswith("compact") else ""
    if tirage and re.fullmatch(r"#[0-9a-fA-F]{3,8}", tirage):
        encre_css = f"light-dark({tirage}, {tirage_sombre})" if tirage_sombre else tirage
        densite += f' data-tirage style="--tirage:{encre_css}"'
    elif tirage:
        avis.append("tirage : attendre une couleur hexadécimale, par exemple « tirage: #00a95c » (ou deux, « #clair #sombre »)")
    # stockage local (filtre des priorités, bandeau lu, jouets) : par cours, sinon par page
    if cours or outils or avertissement or "data-prio=" in motifs:
        cle = cours["cle"] if cours else f"tx:{slug(titre_nu)}:"
        densite += f' data-cle="{e(cle)}" data-page="{e(page_nom)}"'
    sortie = (
        f'<!doctype html>\n<html lang="{e(meta.get("lang", "fr"))}"{densite}>\n<head>\n'
        + "\n".join(t for t in tetiere if t) + f"\n<script>{amorce}</script>\n{bloc_styles}</head>\n<body>\n{page}\n{bloc_script}\n</body>\n</html>\n"
    )
    bilan = {"sections": sum(1 for p in plan if p[0] == 2), "formules": n_formules, "plan": "en ligne" if nav_ligne else "oui" if nav else "non",
             "polices": "liées" if assets else mode, "encre": (tirage or "aucune") + (" (auto)" if encre_auto else ""),
             "jouets": len(re.findall(r'class="jouet\b', motifs)), "cours": cours, "couverture": couv["resume"] if couv else "",
             "icone": fav.get("resume", ""), "onglet": onglet, "molecules": mols}
    return sortie, bilan


# ---------- PDF et image de partage (navigateur sans interface) ----------

def navigateur():
    """Chrome ou Chromium ; à défaut Edge (toujours là sous Windows) ou Brave. CASSETIN_NAVIGATEUR impose un chemin."""
    impose = os.environ.get("CASSETIN_NAVIGATEUR")
    if impose:
        return impose if Path(impose).is_file() else shutil.which(impose)
    if sys.platform == "darwin":
        noms = ("Google Chrome", "Chromium", "Microsoft Edge", "Brave Browser")
        candidats = [Path(r) / f"{n}.app/Contents/MacOS/{n}" for n in noms for r in ("/Applications", Path.home() / "Applications")]
    elif sys.platform == "win32":
        racines = [os.environ[v] for v in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA") if os.environ.get(v)]
        candidats = ([Path(r) / "Google/Chrome/Application/chrome.exe" for r in racines]
                     + [Path(r) / "Microsoft/Edge/Application/msedge.exe" for r in racines])
    else:
        candidats = [shutil.which(n) for n in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
                                               "microsoft-edge", "microsoft-edge-stable", "brave-browser")]
    return next((str(c) for c in candidats if c and Path(c).is_file()), None)


def autonome(sortie, meta, corps, dossier, options, base, cours=None, page_nom="page.html"):
    """La page telle que le navigateur sans interface l'ouvre depuis un dossier temporaire : tout embarqué (en mode
    --assets, elle est reconstruite sans les liens vers le site), politique de sécurité ôtée pour que <base> renvoie
    les images liées au dossier de la page."""
    if options.assets or meta.get("assets"):
        n_avis, n_erreurs = len(avis), len(erreurs)
        seule = argparse.Namespace(**{**vars(options), "assets": None})
        sortie, _ = construire({k: v for k, v in meta.items() if k != "assets"}, corps, dossier, seule, cours, page_nom)
        del avis[n_avis:], erreurs[n_erreurs:]
    sortie = re.sub(r'<meta http-equiv="Content-Security-Policy"[^>]*>\n?', "", sortie, count=1)
    return sortie.replace("<head>\n", f'<head>\n<base href="{html.escape(base)}">\n', 1)


def rendre(page, cible, mode):
    """Ouvre la page dans le navigateur sans interface et écrit cible : PDF (mode « pdf ») ou capture JPEG 1200 × 630
    du haut de la page, en thème clair (mode « apercu »). Rend une description de ce qui a été écrit, ou None."""
    nav = navigateur()
    if not nav:
        erreurs.append(f"{mode} : ni Chrome ni Edge trouvé (CASSETIN_NAVIGATEUR=chemin de l'exécutable pour en désigner un)")
        return None
    with tempfile.TemporaryDirectory(prefix="cassetin-", ignore_cleanup_errors=True) as tmp:
        tmp = Path(tmp)
        source, produit = tmp / "page.html", tmp / ("page.pdf" if mode == "pdf" else "page.jpg")
        if mode == "apercu":
            # l'image montre le document, sans les boutons de l'en-tête ni le bandeau d'avertissement ; une couverture s'y pose à droite du titre
            page = page.replace("</head>", "<style>.tete .outils{visibility:hidden}.avertissement{display:none}</style>\n</head>", 1)
            if 'class="couverture ' in page:
                page = page.replace("<html ", '<html class="tx-apercu" ', 1)
        source.write_text(page, encoding="utf-8")
        commande = [nav, "--headless", "--disable-gpu", "--no-first-run", "--no-default-browser-check", "--disable-extensions",
                    f"--user-data-dir={tmp / 'profil'}", "--virtual-time-budget=8000"]
        if mode == "pdf":
            commande += ["--no-pdf-header-footer", "--print-to-pdf-no-header", f"--print-to-pdf={produit}"]
        else:
            # 800 × 420 vus à 1,5 : la colonne de lecture remplit l'image et le titre reste lisible en vignette
            commande += ["--hide-scrollbars", "--window-size=800,420", "--force-device-scale-factor=1.5", f"--screenshot={produit}"]
        try:
            subprocess.run(commande + [source.as_uri()], capture_output=True, timeout=180)
        except (OSError, subprocess.TimeoutExpired) as x:
            erreurs.append(f"{mode} : {Path(nav).name} a échoué ({x.__class__.__name__})")
            return None
        if not produit.is_file() or produit.stat().st_size == 0:
            erreurs.append(f"{mode} : {Path(nav).name} n'a rien écrit")
            return None
        donnees = produit.read_bytes()
        try:
            cible.write_bytes(donnees)
        except OSError as x:
            erreurs.append(f"{mode} : impossible d'écrire {cible} ({x.strerror or x} ; fichier ouvert ailleurs ?)")
            return None
    if mode == "pdf":
        pages = len(re.findall(rb"/Type\s*/Page(?![a-zA-Z])", donnees))
        return f"{cible} · {pages} page{'s' if pages > 1 else ''} A4 · {Path(nav).stem}" if pages else f"{cible} · {Path(nav).stem}"
    taille = taille_image(donnees)
    return f"{cible} · {taille[0]} × {taille[1]}" if taille else str(cible)


# Dessin décentré dans son SVG : le gabarit centre le cadre de la figure, pas ce qui est dessiné dedans ; un viewBox plus
# large que le dessin laisse un vide d'un côté (marges de 30 et 148 sur 720, par exemple). Mesuré dans le navigateur
# (getBBox à la fin de la lecture de la page, volets ouverts : --dump-dom n'attend pas les polices), pour toute page qui a une figure en SVG.
MESURE_JS = r"""(() => {
  document.querySelectorAll("details").forEach(d => { d.open = true; });
  const out = [];
  // étiquettes d'un schéma : coupées par le bord, posées l'une sur l'autre, ou traversées par un trait
  function etiquettes(s, nom, vb) {
    const inverse = s.getScreenCTM(); if (!inverse) return;
    const M = inverse.inverse(), vers = (e, x, y) => { const p = s.createSVGPoint(); p.x = x; p.y = y; return p.matrixTransform(M.multiply(e.getScreenCTM())); };
    const cite = t => "« " + t.n + " »", boites = [];
    s.querySelectorAll("text").forEach(t => {
      const n = t.textContent.replace(/\s+/g, " ").trim(), st = getComputedStyle(t); if (!n || st.display === "none" || st.visibility === "hidden" || +st.opacity < .05) return;
      const c = t.getBBox(), h = c.height, q = [[c.x, c.y + h * .22], [c.x + c.width, c.y + h * .22], [c.x, c.y + h * .82], [c.x + c.width, c.y + h * .82]].map(([x, y]) => vers(t, x, y)), X = q.map(p => p.x), Y = q.map(p => p.y);
      if (Math.abs(q[1].y - q[0].y) > 2) return;   // texte incliné : son cadre droit ne dit rien
      boites.push({ e: t, n, g: Math.min(...X), d: Math.max(...X), h: Math.min(...Y), b: Math.max(...Y) });
    });
    const dit = (x, quoi) => out.push("étiquette " + quoi + " (" + nom + ") : " + x);
    boites.forEach((t, i) => {
      if (t.g < vb.x - 1 || t.d > vb.x + vb.width + 1 || t.h < vb.y - 1 || t.b > vb.y + vb.height + 1) dit(cite(t), "coupée par le bord du schéma");
      boites.slice(i + 1).forEach(u => { const l = Math.min(t.d, u.d) - Math.max(t.g, u.g), h = Math.min(t.b, u.b) - Math.max(t.h, u.h); if (l > 2 && h > 2) dit(cite(t) + " et " + cite(u), "sur une autre"); });
    });
    // forme pleine dessinée après le trait et avant le texte : elle cache le trait, le texte se lit
    const pleines = [...s.querySelectorAll("rect, circle, ellipse, polygon, path")].filter(c => {
      const st = getComputedStyle(c), a = st.fill.match(/^rgba\(.*,\s*([\d.]+)\)$|\/\s*([\d.]+)\)$/);
      return st.fill !== "none" && !st.fill.startsWith("url") && !(a && +(a[1] || a[2]) < 1) && +st.fillOpacity === 1 && +st.opacity === 1 && !c.closest("defs, marker, clipPath, mask, pattern");
    });
    const cache = (e, t, v) => pleines.some(c => (e.compareDocumentPosition(c) & 4) && (c.compareDocumentPosition(t) & 4) && c.isPointInFill(v.matrixTransform(c.getScreenCTM().inverse().multiply(s.getScreenCTM()))));
    const vus = new Set(), sonde = document.createElement("i"); document.body.append(sonde);
    const pales = ["--trait", "--grille"].map(v => { sonde.style.color = "var(" + v + ")"; return getComputedStyle(sonde).color; }); sonde.remove();   // quadrillage : permis
    s.querySelectorAll("path, line, polyline").forEach(e => {
      const st = getComputedStyle(e); if (st.stroke === "none" || pales.includes(st.stroke) || +st.opacity < .3 || e.closest("defs, marker, clipPath, mask, pattern") || e.querySelector("animate, animateTransform, animateMotion") || e.closest("g:has(> animate)") || (e.parentElement.querySelector(":scope > animateTransform"))) return;
      let L = 0; try { L = e.getTotalLength(); } catch (x) { return; }
      const N = Math.min(600, Math.max(2, Math.ceil(L / 1.5)));
      for (let i = 0; i <= N; i++) {
        const p = e.getPointAtLength(L * i / N), v = vers(e, p.x, p.y);
        boites.forEach(t => { if (!vus.has(t) && v.x > t.g + 2 && v.x < t.d - 2 && v.y > t.h + 1.5 && v.y < t.b - 1.5 && !cache(e, t.e, v)) { vus.add(t); dit(cite(t), "traversée par un trait"); } });
      }
    });
  }
  document.querySelectorAll("main figure").forEach(f => {
    const b0 = f.querySelector("figcaption b");
    const nom = (b0 ? b0.textContent.replace(/\s*\/\s*$/, "").trim() : "") || (f.id ? "#" + f.id : "figure sans légende");
    f.querySelectorAll("svg").forEach(s => {
      if (s.closest(".katex") || (s.parentElement && s.parentElement.closest("svg"))) return;
      const vb = s.viewBox && s.viewBox.baseVal;
      if (!vb || !vb.width) return;
      etiquettes(s, nom, vb);
      let b;
      try { b = s.getBBox(); } catch (e) { return; }
      if (!b.width) return;
      const g = b.x - vb.x, d = vb.x + vb.width - (b.x + b.width);
      if (g < 0 || d < 0) return;
      if (Math.abs(g - d) > Math.max(.08 * vb.width, 12))
        out.push("dessin décentré dans son SVG (" + nom + ") : marges de " + Math.round(g) + " à gauche et " + Math.round(d)
          + " à droite, sur " + Math.round(vb.width) + " de large ; resserrer le viewBox sur le dessin, ou le décaler");
    });
  });
  document.body.setAttribute("data-tx-mesure", out.join("\n"));
})();"""


def a_schema(page):
    """La page a-t-elle une figure en SVG (ce que mesurer_figures contrôle) ?"""
    return any("<svg" in f for f in re.findall(r"<figure\b.*?</figure>", page[page.find("<main"):], re.S))


def mesurer_figures(page):
    """Ajoute aux avis les étiquettes coupées, superposées ou barrées d'un schéma, et les dessins décentrés dans leur SVG
    (page autonome, sans politique de sécurité). Rend False si le contrôle n'a pas pu se faire."""
    nav = navigateur()
    if not nav:
        return False
    i = page.rfind("</body>")   # la dernière : le moteur embarqué écrit aussi « </body> » dans ses chaînes
    if i < 0:
        return False
    page = page[:i] + f"<script>{MESURE_JS}</script>\n" + page[i:]
    with tempfile.TemporaryDirectory(prefix="cassetin-", ignore_cleanup_errors=True) as tmp:
        tmp = Path(tmp)
        source = tmp / "page.html"
        source.write_text(page, encoding="utf-8")
        commande = [nav, "--headless", "--disable-gpu", "--no-first-run", "--no-default-browser-check", "--disable-extensions",
                    f"--user-data-dir={tmp / 'profil'}", "--virtual-time-budget=8000", "--window-size=1400,900", "--dump-dom",
                    source.as_uri()]
        try:
            r = subprocess.run(commande, capture_output=True, timeout=180)
        except (OSError, subprocess.TimeoutExpired):
            return False
    m = re.search(rb'data-tx-mesure="([^"]*)"', r.stdout)
    if m:
        avis.extend(x for x in html.unescape(m.group(1).decode("utf-8", "replace")).split("\n") if x)
    return bool(m)


def exporter(dossier):
    """Fichiers partagés d'un site (mode --assets) ; seuls ceux qui changent sont réécrits."""
    dossier = Path(dossier).expanduser()
    (dossier / "polices").mkdir(parents=True, exist_ok=True)
    (dossier / "katex" / "fonts").mkdir(parents=True, exist_ok=True)

    def ecrire(chemin, donnees):
        donnees = donnees.encode("utf-8") if isinstance(donnees, str) else donnees
        if not chemin.is_file() or chemin.read_bytes() != donnees:
            chemin.write_bytes(donnees)

    css = "\n".join((ASSETS / f).read_text(encoding="utf-8") for f in FEUILLES)
    ecrire(dossier / "cassetin.css", minifier(re.sub(r"/\*@.*?\*/", "", css)))
    js = (ASSETS / "cassetin.js").read_text(encoding="utf-8")
    ecrire(dossier / "cassetin.js", re.sub(r"/\*.*?\*/\n?", "", js, flags=re.S).strip() + "\n")

    # KaTeX : les règles dans katex.css, chaque police dans son fichier (katex/fonts/, noms de la distribution de
    # KaTeX) ; le navigateur ne charge que celles que les formules de la page emploient (assets/katex.css les embarque
    # toutes en base64 : 260 Ko, pour les pages autonomes, qui n'en gardent que les utiles)
    def police_katex(m):
        regle = m.group(0)
        famille = re.search(r'font-family:\s*"?(KaTeX_\w+)', regle).group(1)
        poids = re.search(r"font-weight:\s*(\d+)", regle).group(1)
        style = re.search(r"font-style:\s*(\w+)", regle).group(1)
        nom = f"{famille}-{STYLES_KATEX[(poids, style)]}.woff2"
        ecrire(dossier / "katex" / "fonts" / nom, base64.b64decode(re.search(r"base64,([A-Za-z0-9+/=]+)", regle).group(1)))
        return re.sub(r"url\(data:font/woff2;base64,[A-Za-z0-9+/=]+\)", f"url(katex/fonts/{nom})", regle)
    ecrire(dossier / "katex.css", re.sub(r"@font-face\{[^}]*\}", police_katex, (ASSETS / "katex.css").read_text(encoding="utf-8")))
    ecrire(dossier / "katex.min.js", (ASSETS / "katex.min.js").read_bytes())   # formules écrites à l'exécution (Cours.tex)
    # polices : fichiers complets (pour les pages qui les appellent directement) et leurs deux parts (polices.py)
    for f in (ASSETS / "polices").glob("*.woff2"):
        ecrire(dossier / "polices" / f.name, f.read_bytes())
    print(f"cassetin : feuille de style, moteur, KaTeX (règles et polices à part) et polices exportés dans {dossier}")


def page(src, cible, o):
    """Construit une page : source (Path, ou None pour l'entrée standard), cible .html ; rend le code de sortie."""
    avis.clear(); erreurs.clear()
    meta, brut = lire_source(src if src else "-")
    if o.couverture:
        meta["couverture"] = o.couverture
    # pour le favicon : le texte de la source (blocs ::: icone et ::: couverture), les clés de la page elle-même
    meta["_source"], meta["_propres"] = brut, set(meta)
    est_html = src is not None and src.suffix.lower() in (".html", ".htm")
    corps = brut if est_html else markdown(extraits(brut, src.parent if src else Path.cwd()))
    # cours : un chapitre reprend de l'accueil ce qu'il ne dit pas (encre, densité, auteur, langue…)
    cours = cours_de(src)
    if cours and (meta.get("chapitre") or nom_sortie(src).name == cours["fichier_index"]):
        for k in HERITES:
            if k not in meta and k in cours["index"]:
                meta[k] = cours["index"][k]
        # adresse d'un chapitre : celle du cours, suivie du nom du fichier
        if meta.get("chapitre") and not meta.get("url") and cours["index"].get("url"):
            meta["url"] = cours["index"]["url"].rstrip("/") + "/" + nom_sortie(src).stem
    else:
        cours = None
    # image de partage : preview.jpg à côté d'un index.html (comme les autres pages du site), nom.preview.jpg sinon
    apercu = cible.with_name("preview.jpg" if cible.name == "index.html" else cible.stem + ".preview.jpg") if o.apercu else None
    if apercu and not meta.get("url"):
        avis.append("--apercu sans « url: » dans l'en-tête : image écrite, mais sans balises de partage (og:image veut une adresse absolue)")
    elif apercu and not meta.get("image"):
        adresse = meta["url"].rstrip("/") + "/" if cible.name == "index.html" else meta["url"]
        meta["image"], meta["_apercu"] = urljoin(adresse, apercu.name), "oui"
    dossier = src.parent if src else Path.cwd()
    page_nom = nom_sortie(src).name if src else cible.name
    if o.planche:
        lang = meta.get("lang", "fr")[:2].lower()
        encre = meta.get("tirage") or encre_par_defaut(cours["nom"] if cours else nu(html.escape(meta.get("titre", ""))))
        meta_p = {"titre": "Couvertures", "soustitre": meta.get("titre", ""), "surtitre": "Planche", "numeros": "non",
                  "lettrine": "non", "prive": "oui", "lang": lang, "tirage": encre, "onglet": "Couvertures · " + (meta.get("court") or meta.get("titre", "")),
                  "description": "Chaque motif de couverture, pour choisir la ligne « couverture: » de l'en-tête."}
        corps_t, plan_t, _ = titres(blocs_titres(corps, TEXTES.get(lang, TEXTES["en"])), dict(meta))
        planche = couverture.planche(dict(meta, tirage=encre), corps_t, plan_t, lang, avis, corps, o.planche)
        ecrite, _ = construire(meta_p, planche, dossier, o)
        cible.parent.mkdir(parents=True, exist_ok=True)
        cible.with_name(cible.stem + ".couvertures.html").write_text(ecrite, encoding="utf-8")
    if getattr(o, "icones", False):
        lang = meta.get("lang", "fr")[:2].lower()
        encre = meta.get("tirage") or encre_par_defaut(cours["nom"] if cours else nu(html.escape(meta.get("titre", ""))))
        meta_i = {"titre": "Favicons", "soustitre": meta.get("titre", ""), "surtitre": "Planche", "numeros": "non", "lettrine": "non",
                  "prive": "oui", "lang": lang, "tirage": encre, "icone": "grille", "onglet": "Favicons · " + (meta.get("court") or meta.get("titre", "")),
                  "description": "Chaque favicon à l'encre de la page, à 16, 32 et 64 px, sur un onglet clair et un sombre."}
        intro = ("<p>Le favicon de cette page, par défaut : <code>" + html.escape(icone.choisir(meta, encre, meta.get("_source", ""), lang)["resume"])
                 + "</code>. Pour en choisir un autre : la ligne sous chaque marque, dans l'en-tête (sous elle, les motifs de couverture "
                 "qui y renvoient) ; « claire », « sombre », « rond » ou « nu » à la suite pour la teinte et la forme.</p>")
        ecrite, _ = construire(meta_i, intro + icone.planche(encre), dossier, o)
        cible.parent.mkdir(parents=True, exist_ok=True)
        cible.with_name(cible.stem + ".icones.html").write_text(ecrite, encoding="utf-8")
    sortie, bilan = construire(meta, corps, dossier, o, cours, page_nom)
    cible.parent.mkdir(parents=True, exist_ok=True)
    cible.write_text(sortie, encoding="utf-8")
    produits, schemas, controles = [], a_schema(sortie), True
    if o.pdf or apercu or schemas:
        rendu = autonome(sortie, meta, corps, dossier, o, cible.resolve().parent.as_uri() + "/", cours, page_nom)
        if schemas:
            controles = mesurer_figures(rendu)
        if o.pdf:
            produits.append(("pdf", rendre(rendu, cible.with_suffix(".pdf"), "pdf")))
        if apercu:
            produits.append(("aperçu", rendre(rendu, apercu, "apercu")))
    poids = len(sortie.encode()) / 1024
    etat = "ERREURS" if erreurs else "OK"
    extra = f" · {bilan['jouets']} jouet{'s' if bilan['jouets'] > 1 else ''}" if bilan["jouets"] else ""
    if bilan["cours"]:
        extra += f" · cours « {bilan['cours']['nom']} » ({len(bilan['cours']['chapitres'])} chapitres)"
    print(f"{etat} {cible} · {poids:.0f} Ko · {bilan['sections']} sections · {bilan['formules']} formules · "
          f"plan {bilan['plan']} · polices {bilan['polices']} · encre {bilan['encre']}{extra}")
    if bilan["couverture"]:
        print(f"  couverture : {bilan['couverture']}")
    print(f"  onglet : « {bilan['onglet']} » · favicon : {bilan['icone']}")
    if bilan["molecules"]:
        # la formule brute que le SMILES donne : à comparer avec celle attendue (un SMILES juste peut dire une autre molécule)
        print("  molécules : " + " ; ".join(f"{nom} {formule}" for nom, formule in bilan["molecules"]))
    for nom, ecrit in produits:
        if ecrit:
            print(f"  {nom} : {ecrit}")
    if not controles:
        print("  schémas : non contrôlés (il faut Chrome ou Edge) ; regarder leurs étiquettes")
    for x in erreurs[:30]:
        print("  erreur : " + x)
    for x in list(dict.fromkeys(avis))[:30]:
        print("  avis : " + x)
    if o.ouvrir:
        # vitrine (plugin atelier-vitrine) : dans un panneau à côté de l'agent quand le terminal en a un, sinon le navigateur
        vitrine = shutil.which("vitrine")   # sous Windows : vitrine.cmd, que seul son chemin complet lance
        if vitrine:
            subprocess.run([vitrine, str(cible)], check=False)
        elif sys.platform == "win32":
            os.startfile(str(cible))
        else:
            subprocess.run(["open" if sys.platform == "darwin" else "xdg-open", str(cible)], check=False)
    return 2 if erreurs else 0


def main():
    p = argparse.ArgumentParser(description="Assemble une page cassetin à partir d'une source Markdown ou HTML.")
    p.add_argument("source", nargs="?", help="fichier .md ou .tx.html (« - » : entrée standard, Markdown), ou un dossier "
                                             "(toutes ses sources : un cours entier)")
    p.add_argument("-o", "--sortie", help="fichier produit (défaut : même nom, en .html) ; pour un dossier, dossier de sortie")
    p.add_argument("--ouvrir", action="store_true", help="ouvrir la page : dans le panneau de vitrine s'il est installé, sinon dans le navigateur")
    p.add_argument("--polices", choices=["embarquees", "locales"], help="embarquees (défaut) ou locales (MLModern et New Computer Modern du système)")
    p.add_argument("--assets", help="adresse d'un dossier exporté (site) : styles, moteur et polices liés au lieu d'être embarqués")
    p.add_argument("--images", choices=["embarquees", "liees"], default="embarquees")
    p.add_argument("--pdf", action="store_true", help="écrire aussi nom.pdf (A4) à côté de la page : Chrome sans interface, ou Edge")
    p.add_argument("--apercu", action="store_true",
                   help="image de partage 1200 × 630 (haut de la page, thème clair) à côté de la page ; og:image si l'en-tête a url:")
    p.add_argument("--couverture", nargs="?", const="oui", metavar="MOTIF",
                   help="couverture du document (comme « couverture: » dans l'en-tête, qu'elle remplace) ; voir couverture.md")
    p.add_argument("--planche", nargs="?", const="tout", metavar="CHOIX",
                   help="écrire aussi nom.couvertures.html : la couverture dans chaque motif, rangée par domaine, pour choisir "
                        "(CHOIX : un domaine, comme « risques », ou des motifs séparés par des virgules)")
    p.add_argument("--icones", action="store_true", help="écrire aussi nom.icones.html : chaque favicon à l'encre de la page, pour choisir")
    p.add_argument("--motifs", nargs="?", const="", metavar="SUJET",
                   help="lister les motifs de couverture par domaine (avec SUJET : ceux qui lui conviennent), puis quitter")
    p.add_argument("--exporter", metavar="DOSSIER", help="écrire les fichiers partagés pour un site, puis quitter")
    o = p.parse_args()
    if o.motifs is not None:
        if o.motifs.strip():
            trouves = couverture.proposer(o.motifs)
            for m, sc in trouves:
                print(f"couverture: {m:13} {couverture.dessin(m)} ({couverture.DOMAINE[m]})")
            # rien de direct : les motifs des domaines nommés, sinon la liste des domaines (jamais les 213 d'un coup)
            if not trouves and (proches := couverture.domaines(o.motifs)):
                print(couverture.catalogue_domaines(proches))
            elif not trouves:
                print("aucun mot du sujet ne désigne un motif ; relancer --motifs avec un de ces domaines, ou « couverture: oui » :")
                print("\n".join(f"- {dom} ({len(ms)})" for dom, ms in couverture.CATALOGUE.items()))
        else:
            print(couverture.catalogue_court())
        return 0
    if o.exporter:
        exporter(o.exporter)
        return 0
    if not o.source:
        p.error("source manquante")
    if o.source == "-":
        if not o.sortie:
            p.error("avec « - », préciser -o")
        return page(None, Path(o.sortie), o)
    src = Path(o.source)
    if src.is_dir():
        sources = sorted(f for f in src.iterdir() if f.suffix.lower() == ".md" or f.name.lower().endswith((".tx.html", ".src.html")))
        if not sources:
            p.error(f"aucune source (.md, .tx.html) dans {src}")
        sortie = Path(o.sortie) if o.sortie else src
        ouvrir, codes = o.ouvrir, []
        for f in sources:
            o.ouvrir = ouvrir and nom_sortie(f).name == "index.html"
            codes.append(page(f, sortie / nom_sortie(f).name, o))
        return max(codes)
    if src.suffix.lower() in (".html", ".htm") and not o.sortie and nom_sortie(src) == src:
        p.error("source HTML : la nommer « nom.tx.html » ou préciser -o, pour ne pas l'écraser")
    return page(src, Path(o.sortie) if o.sortie else nom_sortie(src), o)


if __name__ == "__main__":
    sys.exit(main())
