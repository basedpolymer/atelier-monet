#!/usr/bin/env python3
"""Bibliographie de cassetin : un fichier JSON de références (champs de CSL-JSON, ceux que rend Crossref), des citations
« [Clé 2026]{.src} » qui deviennent des liens vers la liste, et le bloc « ::: bibliographie » qui écrit cette liste.

En-tête de la page :  biblio: refs.json

Le fichier : un objet dont chaque clé est le nom cité dans le texte (« Hay 2026 ») :

    {"Hay 2026": {"author": [{"family": "Hay", "given": "Phillipa"}], "title": "…", "container-title": "…",
                  "issued": {"date-parts": [[2026]]}, "volume": "12", "page": "5", "DOI": "10.1038/…",
                  "groupe": "Synthèses", "note": "phrase affichée après la référence", "marque": "lu en entier"}}

Champs propres au gabarit, tous facultatifs : « groupe » (titre sous lequel ranger l'entrée ; sans lui, une seule liste
alphabétique), « note », « marque » (étiquette courte), « URL » pour une source sans DOI.

À la main :

    python3 biblio.py refs.json ajouter 10.1038/s41572-026-00726-6 [--cle "Hay 2026"] [--groupe "Synthèses"] [--note "…"]
    python3 biblio.py refs.json completer      (va chercher chez Crossref ce qui manque aux entrées qui ont un DOI)
    python3 biblio.py refs.json verifier       (entrées incomplètes, DOI en double)

Les métadonnées viennent de l'API publique de Crossref ; seul le DOI y est envoyé.
"""
import argparse
import html
import json
import re
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

TEXTES = {
    "fr": {"et": "et", "etal": "et al.", "retour": "Retour au passage qui cite cette source", "cite": "cité",
           "sans_date": "s. d.", "volet": "Liste des {n} références", "volet1": "La référence"},
    "en": {"et": "and", "etal": "et al.", "retour": "Back to the passage citing this source", "cite": "cited",
           "sans_date": "n.d.", "volet": "List of {n} references", "volet1": "The reference"},
}
ESPACES = re.compile(r"(?:&nbsp;|&#160;|&#8239;|&#x202f;|[  \s])+", re.I)
MAX_AUTEURS = 3


def slug(texte):
    t = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


def charger(chemin):
    """Lit le fichier ; rend {clé: entrée}. Lève ValueError avec un message lisible."""
    try:
        donnees = json.loads(Path(chemin).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ValueError(f"biblio : fichier introuvable : {chemin}")
    except json.JSONDecodeError as x:
        raise ValueError(f"biblio : {Path(chemin).name} n'est pas du JSON valide (ligne {x.lineno})")
    if isinstance(donnees, list):   # CSL-JSON ordinaire : une liste d'entrées, la clé est leur « id »
        donnees = {str(d.get("id", i)): d for i, d in enumerate(donnees)}
    if not isinstance(donnees, dict):
        raise ValueError("biblio : attendu un objet {clé: référence}")
    return donnees


def annee(r):
    for champ in ("issued", "published", "published-print", "published-online"):
        parts = (r.get(champ) or {}).get("date-parts") or [[]]
        if parts and parts[0] and parts[0][0]:
            return str(parts[0][0])
    return str(r.get("annee", "")) or ""


def nom_court(a):
    """« Hay P » ; une institution garde son nom entier."""
    if a.get("literal") or a.get("name"):
        return a.get("literal") or a.get("name")
    initiales = "".join(m[0].upper() for m in re.split(r"[\s.\-]+", a.get("given", "")) if m)
    return (a.get("family", "") + " " + initiales).strip()


def auteurs(r, T):
    liste = [nom_court(a) for a in r.get("author") or [] if nom_court(a)]
    if len(liste) > MAX_AUTEURS:
        return ", ".join(liste[:MAX_AUTEURS]) + ", " + T["etal"]
    return ", ".join(liste)


def premier(valeur):
    return (valeur[0] if valeur else "") if isinstance(valeur, list) else (valeur or "")


def propre(titre):
    """Titre de Crossref : balises JATS et espaces en trop retirés, point final ôté."""
    t = re.sub(r"<[^>]+>", "", html.unescape(premier(titre)))
    return re.sub(r"\s+", " ", t).strip().rstrip(".")


def reference(r, T, balises=True):
    """La référence rédigée : auteurs, titre, revue, année ; volume : pages. Texte nu si balises=False (infobulle)."""
    e = html.escape if balises else (lambda x: x)
    morceaux = []
    qui = auteurs(r, T)
    if qui:
        morceaux.append(e(qui))
    titre = propre(r.get("title"))
    if titre:
        morceaux.append(e(titre))
    revue = propre(r.get("container-title-short") or r.get("short-container-title")) or propre(r.get("container-title")) or propre(r.get("publisher") if not r.get("DOI") else "")
    suite = annee(r) or T["sans_date"]
    if r.get("volume"):
        suite += "\u202f; " + str(r["volume"])   # espace fine insécable : le point-virgule ne passe pas en début de ligne
        if r.get("issue"):
            suite += f"({r['issue']})"
    pages = r.get("page") or r.get("article-number")
    if pages:
        suite += "\u202f: " + str(pages).replace("-", "–")
    if revue:
        morceaux.append((f"<i>{e(revue)}</i>" if balises else revue) + ", " + e(suite))
    else:
        morceaux.append(e(suite))
    return ". ".join(m.rstrip(".") if not m.endswith(T["etal"]) else m[:-1] for m in morceaux) + "."


def lien(r):
    if r.get("DOI"):
        return "https://doi.org/" + urllib.parse.quote(r["DOI"], safe="/:;()<>-._~")
    return r.get("URL", "")


def citer(corps, refs, lang, avis):
    """Chaque « Clé » d'un <span class="src"> connue du fichier devient un lien vers son entrée ; rend le corps et, par
    clé, la liste des ancres des passages qui la citent. Une clé peut être suivie d'une précision (« , p. 12 »)."""
    T = TEXTES.get(lang, TEXTES["en"])
    cles = sorted(refs, key=len, reverse=True)
    normales = {re.sub(r"\s+", " ", c).strip().lower(): c for c in cles}
    appels = {}

    def un(m):
        dedans = m.group(1)
        if "<a " in dedans:
            return m.group(0)
        sortie = []
        for morceau in re.split(r"((?:&nbsp;|&#8239;|[  \s])*;\s*)", dedans):
            if not morceau or re.fullmatch(r"(?:&nbsp;|&#8239;|[  \s])*;\s*", morceau):
                sortie.append(morceau)
                continue
            nu = ESPACES.sub(" ", re.sub(r"<[^>]+>", "", html.unescape(morceau))).strip().lower()
            cle = next((normales[n] for n in sorted(normales, key=len, reverse=True)
                        if nu == n or nu.startswith(n + ",") or nu.startswith(n + " ")), None)
            if cle is None:
                avis.append(f"source absente de la bibliographie : {re.sub(r'<[^>]+>', '', morceau).strip()[:60]}")
                sortie.append(morceau)
                continue
            ident = slug(cle)
            n = len(appels.setdefault(cle, [])) + 1
            ancre = f"cit-{ident}-{n}"
            appels[cle].append(ancre)
            info = html.escape(reference(refs[cle], T, balises=False), quote=True)
            sortie.append(f'<a class="cite" id="{ancre}" href="#ref-{ident}" data-ref="{info}">{morceau}</a>')
        return f'<span class="src">{"".join(sortie)}</span>'

    return re.sub(r'<span class="src">(.*?)</span>', un, corps, flags=re.S), appels


def liste(refs, appels, lang, citees=False):
    """Le HTML de la bibliographie : par groupe (dans l'ordre du fichier) si des entrées en ont un, puis par clé."""
    T = TEXTES.get(lang, TEXTES["en"])
    e = html.escape
    groupes = {}
    for cle, r in refs.items():
        if citees and cle not in appels:
            continue
        groupes.setdefault(r.get("groupe", ""), []).append(cle)
    tri = lambda c: (slug(c.rsplit(" ", 1)[0]), annee(refs[c]), slug(c))
    sortie = []
    for groupe, cles in groupes.items():
        if groupe:
            sortie.append(f'<p class="bib-groupe">{e(groupe)}</p>')
        sortie.append('<ul class="bib">')
        for cle in sorted(cles, key=tri):
            r = refs[cle]
            ligne = f'<li id="ref-{slug(cle)}"><span class="bib-cle">{e(cle)}</span> {reference(r, T)}'
            adresse = lien(r)
            if adresse:
                montre = "doi:" + r["DOI"] if r.get("DOI") else re.sub(r"^https?://(www\.)?", "", adresse).rstrip("/")
                ligne += f' <a class="bib-lien" href="{e(adresse, quote=True)}">{e(montre)}</a>'
            if r.get("marque"):
                ligne += f' <span class="bib-marque">{e(r["marque"])}</span>'
            if r.get("note"):
                ligne += f' <span class="bib-note">{e(r["note"])}</span>'
            retours = appels.get(cle, [])
            if retours:
                lettres = "".join(f'<a href="#{a}" title="{e(T["retour"], quote=True)}">{chr(97 + i % 26) if len(retours) > 1 else "↑"}</a>'
                                  for i, a in enumerate(retours))
                ligne += f' <span class="bib-retours" aria-label="{T["cite"]}">{"↑ " if len(retours) > 1 else ""}{lettres}</span>'
            sortie.append(ligne + "</li>")
        sortie.append("</ul>")
    return "\n".join(sortie)


def poser(corps, meta, dossier, lang, avis):
    """Passe de construction : liens des citations, puis liste à la place du bloc « ::: bibliographie »."""
    chemin = (meta.get("biblio") or "").strip()
    bloc = re.search(r'<div class="bibliographie"([^>]*)>(.*?)</div>', corps, re.S)
    if not chemin:
        if bloc:
            avis.append("bloc « ::: bibliographie » sans « biblio: fichier.json » dans l'en-tête")
        return corps
    try:
        refs = charger(Path(dossier) / chemin)
    except ValueError as x:
        avis.append(str(x))
        return corps
    corps, appels = citer(corps, refs, lang, avis)
    bloc = re.search(r'<div class="bibliographie"([^>]*)>(.*?)</div>', corps, re.S)
    if not bloc:
        if appels or not meta.get("cours"):   # l'accueil d'un cours la donne à ses chapitres, sans forcément citer
            avis.append("biblio : aucun bloc « ::: bibliographie » où écrire la liste des références")
        return corps
    citees = 'data-citees="oui"' in bloc.group(1) or 'citees="oui"' in bloc.group(1)
    ouverte = 'ouverte="oui"' in bloc.group(1)
    dedans = bloc.group(2) + liste(refs, appels, lang, citees)
    if ouverte:
        rendu = f'<div class="bibliographie">{dedans}</div>'
    else:
        # repliée par défaut : une longue liste ne pèse plus sur la page ; un clic sur une citation ouvre le volet
        # (cassetin.js), l'impression le déplie et n'en garde pas le titre (cassetin.css)
        T = TEXTES.get(lang, TEXTES["en"])
        n = dedans.count('<li id="ref-')
        resume = T["volet"].format(n=n) if n != 1 else T["volet1"]
        rendu = (f'<details class="bibliographie"><summary>{resume}</summary>'
                 f'<div class="corps">{dedans}</div></details>')
    return corps[:bloc.start()] + rendu + corps[bloc.end():]


# ── en ligne de commande ────────────────────────────────────────────────────────────────────────────────────────────

GARDES = ("author", "title", "container-title", "container-title-short", "issued", "volume", "issue", "page",
          "article-number", "DOI", "type", "publisher")


def crossref(doi):
    """Métadonnées d'un DOI chez Crossref, réduites aux champs utiles."""
    adresse = "https://api.crossref.org/works/" + urllib.parse.quote(doi, safe="/")
    requete = urllib.request.Request(adresse, headers={"User-Agent": "cassetin-biblio/1.0"})
    with urllib.request.urlopen(requete, timeout=30) as r:
        m = json.load(r)["message"]
    m["container-title-short"] = m.get("short-container-title")
    # l'année citée d'usage est celle du numéro imprimé ; « issued » donne la première mise en ligne
    for champ in ("published-print", "issued", "published", "published-online", "created"):
        if ((m.get(champ) or {}).get("date-parts") or [[None]])[0][0]:
            m["issued"] = m[champ]
            break
    r = {}
    for k in GARDES:
        v = m.get(k)
        if k in ("title", "container-title", "container-title-short"):
            v = propre(v)
        if k == "author" and v:
            v = [{c: a[c] for c in ("family", "given", "name") if a.get(c)} for a in v]
        if k == "issued" and v:
            v = {"date-parts": [v["date-parts"][0][:1]]}
        if v:
            r[k] = v
    return r


def cle_auto(r, lang="fr"):
    T = TEXTES.get(lang, TEXTES["en"])
    noms = [a.get("family") or a.get("name") or a.get("literal") or "" for a in r.get("author") or []]
    qui = noms[0] if len(noms) != 2 else f"{noms[0]} {T['et']} {noms[1]}"
    return f"{qui or 'Anonyme'} {annee(r)}".strip()


def main():
    p = argparse.ArgumentParser(description="Bibliographie d'une page cassetin (fichier JSON de références).")
    p.add_argument("fichier")
    p.add_argument("action", choices=("ajouter", "completer", "verifier"))
    p.add_argument("doi", nargs="*")
    p.add_argument("--cle")
    p.add_argument("--groupe")
    p.add_argument("--note")
    p.add_argument("--marque")
    o = p.parse_args()
    chemin = Path(o.fichier)
    refs = charger(chemin) if chemin.exists() else {}
    ecrire = lambda: chemin.write_text(json.dumps(refs, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    if o.action == "ajouter":
        for doi in o.doi:
            doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", doi.strip())
            try:
                r = crossref(doi)
            except (urllib.error.URLError, KeyError, ValueError) as x:
                print(f"échec : {doi} ({x})")
                continue
            cle = o.cle if o.cle and len(o.doi) == 1 else cle_auto(r)
            while cle in refs and refs[cle].get("DOI", "").lower() != doi.lower():
                cle += "b" if not cle[-1].isalpha() else chr(ord(cle[-1]) + 1)
            for champ in ("groupe", "note", "marque"):
                if getattr(o, champ):
                    r[champ] = getattr(o, champ)
            refs[cle] = {**refs.get(cle, {}), **r}
            print(f"{cle} : {reference(refs[cle], TEXTES['fr'], balises=False)}")
        ecrire()
    elif o.action == "completer":
        for cle, r in refs.items():
            if r.get("DOI") and not r.get("title"):
                try:
                    refs[cle] = {**crossref(r["DOI"]), **r}
                    print(f"{cle} : complétée")
                except (urllib.error.URLError, KeyError, ValueError) as x:
                    print(f"échec : {cle} ({r['DOI']} : {x})")
        ecrire()
    else:
        vus, defauts = {}, 0
        for cle, r in refs.items():
            manque = [c for c in ("title", "author") if not r.get(c)] + ([] if annee(r) else ["année"])
            if not (r.get("DOI") or r.get("URL")):
                manque.append("DOI ou URL")
            a = annee(r)
            if a and a not in cle:
                manque.append(f"la clé ne porte pas l'année {a}")
            if r.get("DOI") and vus.setdefault(r["DOI"].lower(), cle) != cle:
                manque.append(f"même DOI que « {vus[r['DOI'].lower()]} »")
            if manque:
                defauts += 1
                print(f"{cle} : " + ", ".join(manque))
        print(f"{len(refs)} références, {defauts} à revoir")
        sys.exit(1 if defauts else 0)


if __name__ == "__main__":
    main()
