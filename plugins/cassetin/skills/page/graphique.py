"""Graphiques tirés d'un tableau : « ::: graphique {unite="%"} », un tableau Markdown avec sa légende, « ::: » → une figure SVG.

Les chiffres restent dans la source ; la place des noms, l'échelle, les étiquettes et le texte de remplacement sont calculés
à la construction. Première colonne : les noms des lignes (ou l'abscisse d'une courbe) ; une série par autre colonne."""
import colorsys
import html
import math
import re

L = 440            # largeur du dessin : 12 px y restent lisibles dans les 320 px utiles d'un petit téléphone, sans défilement
CORPS = 12
COULEURS = ("tirage", "bleu", "orange", "violet", "vert", "rouge", "cyan", "gris", "encre")
TEINTES = {"bleu": "#0078bf", "orange": "#ff6c2f", "violet": "#765ba7", "vert": "#00a95c", "rouge": "#f15060"}
# chasses de Latin Modern Sans, en centièmes de cadratin (les autres caractères : 52)
CHASSES = {c: n for n, s in {
    25: "ilîïj", 28: "',.:;I|’[]", 31: "f!", 33: " -r\u202f", 36: "t", 38: "s°()", 44: "cezçèéêë", 46: "vxy", 47: "?J", 48: "aàâ", 49: "k",
    54: "L", 57: "SF", 60: "EÉ€Z", 64: "CPR", 68: "ABGVXYTwKU", 72: "HNDOQ", 78: "&+<=>·×œ−≈m", 85: "#%M", 94: "W", 100: "—"}.items() for c in s}
ABSENT = re.compile(r"|[-–—…?]|n\.? ?[dscar]\.?|n/[ad]|nd|ns|absent|inconnu|aucune? donnée|no data|unknown", re.I)   # « n. d. » : voulu, sans avis
NOMBRE = re.compile(r"[-−+]?\d{1,3}(?:[ \u00a0\u202f]\d{3})+(?!\d)(?:[.,]\d+)?|[-−+]?\d+(?:[.,]\d+)*")


def largeur(texte, corps=CORPS):
    return sum(CHASSES.get(c, 52) for c in texte) * corps / 100


def texte_nu(fragment):
    t = re.sub(r"\\\((.+?)\\\)", r"\1", re.sub(r"<[^>]+>", "", fragment), flags=re.S)
    return re.sub(r"[ \t\r\n]+", " ", html.unescape(t)).strip()


def valeur(t, lang):
    """Le nombre écrit « 1 234,5 » (en anglais : « 1,234.5 »)."""
    t = re.sub(r"[ \u00a0\u202f]", "", t).replace("−", "-")
    if lang == "en":
        t = re.sub(r",(?=\d{3}(?!\d))", "", t)
    return float(t.replace(",", ".")) if t.count(",") + t.count(".") < 2 else None


def lire(cellule, lang):
    """(nombre ou None, faut-il le signaler). « × 5,86 », « 1,4 % » et « < 237 » se lisent ; « n. d. » reste un texte."""
    trouves = NOMBRE.findall(cellule)
    if not trouves:
        return None, False
    v = valeur(trouves[0], lang)
    return v, len(trouves) > 1 or v is None


def pas_rond(etendue, n):
    brut = etendue / n
    dix = 10 ** math.floor(math.log10(brut))
    return next(m * dix for m in (1, 2, 2.5, 5, 10) if m * dix >= brut * .999)


def graduations(a, b, n):
    p = pas_rond(b - a, n)
    return p, [k * p for k in range(math.ceil(a / p - 1e-9), math.floor(b / p + 1e-9) + 1)]


def ecrire(v, pas, lang, annee=False):
    d = next((k for k in range(9) if abs(pas * 10 ** k - round(pas * 10 ** k)) < 1e-6 * pas * 10 ** k), 9)
    s = f"{abs(v):.{d}f}"
    entier, _, dec = s.partition(".")
    if len(entier) > 4 and not annee:
        entier = f"{int(entier):,}".replace(",", "," if lang == "en" else "\u202f")
    return ("−" if v < 0 and float(s) else "") + entier + (("." if lang == "en" else ",") + dec if dec else "")


def texte(x, y, t, ancre="start", doux=False, gras=False):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{CORPS}"' + (f' text-anchor="{ancre}"' if ancre != "start" else "")
            + (' font-weight="700"' if gras else "") + (' style="fill:var(--doux)"' if doux else "") + f">{html.escape(t, quote=False)}</text>")


def encre(nom):
    return {"tirage": "var(--tirage-texte, currentColor)", "encre": "currentColor"}.get(nom, f"var(--{nom})")


def suite_couleurs(tirage):
    """L'encre de la page, puis les couleurs du gabarit dont la teinte s'en éloigne."""
    def teinte(c):
        c = c.lstrip("#")
        c = "".join(x * 2 for x in c[:3]) if len(c) < 6 else c
        return colorsys.rgb_to_hsv(*(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)))[0] * 360
    if not re.fullmatch(r"#[0-9a-fA-F]{3,8}", tirage or ""):
        return ["tirage", *TEINTES]
    h = teinte(tirage)
    return ["tirage"] + [n for n, c in TEINTES.items() if abs((teinte(c) - h + 180) % 360 - 180) > 30]


def couper(t, maxi):
    lignes = [""]
    for mot in t.split(" "):
        if lignes[-1] and largeur(lignes[-1] + " " + mot) > maxi:
            lignes.append(mot)
        else:
            lignes[-1] = (lignes[-1] + " " + mot).strip()
    return lignes


def entete(series, teintes, unite, legende):
    """Légende des couleurs à gauche, unité à droite ou sur sa ligne. Rend (dessin, hauteur prise)."""
    dessin, x, y = [], 0, 11
    for s, c in zip(series, teintes) if legende else ():
        l = 17 + largeur(s)
        if x and x + l > L:
            x, y = 0, y + 18
        dessin += [f'<rect x="{x:.1f}" y="{y - 10}" width="11" height="11" fill="{encre(c)}"/>', texte(x + 17, y, s)]
        x += l + 18
    if unite:
        if x and x + largeur(unite) > L:
            x, y = 0, y + 18
        dessin.append(texte(L, y, unite, "end", doux=True))
    return dessin, y + 9 if dessin else 0


def barres(noms, series, cases, o):
    dessin, haut = entete(series, o["teintes"], o["unite"], len(series) > 1)
    repere = o["repere"]
    noms = [couper(n, 170) for n in noms]
    vals = [v for ligne in cases for v, _ in ligne if v is not None] + ([repere[0]] if repere else [])
    mini, maxi = min(0, *vals), max(0, *vals)
    x0 = max(largeur(l) for n in noms for l in n) + 8
    x0 += max((largeur(t) + 6 for ligne in cases for v, t in ligne if v is not None and v < 0), default=0)
    x1 = L - max((largeur(t) + 6 for ligne in cases for v, t in ligne if v is None or v >= 0), default=0)
    X = lambda v: x0 + (v - mini) / ((maxi - mini) or 1) * (x1 - x0)
    e = 18 if len(series) == 1 else 14
    y = haut + (4 if haut else 0)
    debut = y
    for i, (nom, ligne) in enumerate(zip(noms, cases)):
        h = max(len(series) * (e + 1) - 1, len(nom) * 14)
        milieu = y + h / 2
        bord = max(largeur(l) for n in noms for l in n)
        dessin += [texte(bord, milieu + 4.2 + 14 * (k - (len(nom) - 1) / 2), l, "end") for k, l in enumerate(nom)]
        b = milieu - (len(series) * (e + 1) - 1) / 2
        for k, (v, t) in enumerate(ligne):
            c = o["teintes"][i if o["par_ligne"] else k]
            if v:
                a, z = sorted((X(0), X(v)))
                dessin.append(f'<rect x="{a:.1f}" y="{b:.1f}" width="{max(z - a, .75):.1f}" height="{e}" fill="{encre(c)}"/>')
            g = (v or 0) < 0
            xt = X(v or 0) + (-5 if g else 5)
            if repere and t:    # l'étiquette passe de l'autre côté du trait de repère plutôt que dessous
                r, l = X(repere[0]), largeur(t)
                if not g and xt - 3 < r < xt + l + 3 and r + 5 + l <= L:
                    xt = r + 5
                elif g and xt - l - 3 < r < xt + 3:
                    xt = r - 5
            if t:
                dessin.append(texte(xt, b + e / 2 + 4.2, t, "end" if g else "start", doux=len(series) > 1 or v is None))
            b += e + 1
        y += h + 10
    y -= 10
    dessin.append(f'<line x1="{X(0):.1f}" y1="{debut - 3:.1f}" x2="{X(0):.1f}" y2="{y + 3:.1f}" stroke="var(--trait)"/>')
    if repere:
        r = X(repere[0])
        dessin.append(f'<line x1="{r:.1f}" y1="{debut - 3:.1f}" x2="{r:.1f}" y2="{y + 6:.1f}" stroke="currentColor" stroke-width="1.3" stroke-dasharray="4 3"/>')
        l = largeur(repere[1])
        dessin.append(texte(min(max(r, l / 2), L - l / 2), y + 20, repere[1], "middle", doux=True))
        y += 21
    return dessin, y + 4


def courbes(noms, series, cases, o):
    repere, lang = o["repere"], o["lang"]
    n, m = len(noms), len(series)
    strict = [valeur(t, lang) if NOMBRE.fullmatch(t) else None for t in noms]
    continu = None not in strict and len(set(strict)) == n
    xs = strict if continu else list(range(n))
    ordre = sorted(range(n), key=lambda i: xs[i])
    vals = [v for ligne in cases for v, _ in ligne if v is not None] + ([repere[0]] if repere else [])
    mini, maxi = min(vals), max(vals)
    if mini >= 0 and mini < maxi / 2 or mini == maxi:      # l'axe part de zéro, sauf si les valeurs en sont loin
        mini, maxi = min(0, mini), max(0, maxi) or 1
    pas, _ = graduations(mini, maxi, 5)
    mini, maxi = math.floor(mini / pas + 1e-9) * pas, math.ceil(maxi / pas - 1e-9) * pas
    _, ty = graduations(mini, maxi, (maxi - mini) / pas)
    haut = 24 if o["unite"] or repere else 8
    bas = haut + 210
    x0 = max(largeur(ecrire(v, pas, lang)) for v in ty) + 8
    x1 = L - (max(largeur(s) for s in series) + 24 if m > 1 else 8)
    X = lambda v: x0 + 6 + (v - xs[ordre[0]]) / ((xs[ordre[-1]] - xs[ordre[0]]) or 1) * (x1 - x0 - 12)
    Y = lambda v: bas - (v - mini) / (maxi - mini) * (bas - haut)
    dessin = [texte(0, 11, o["unite"], doux=True)] if o["unite"] else []
    for v in ty:
        dessin += [f'<line x1="{x0:.1f}" y1="{Y(v):.1f}" x2="{x1:.1f}" y2="{Y(v):.1f}" stroke="var(--{"trait" if v == ty[0] else "grille"})"/>',
                   texte(x0 - 8, Y(v) + 4.2, ecrire(v, pas, lang), "end", doux=True)]
    # abscisses : celles du tableau tant qu'elles tiennent, sinon des graduations rondes (ou un nom sur deux, sur trois…)
    marques = [(X(xs[i]), noms[i]) for i in ordre]
    serre = lambda q: any(b[0] - a[0] < (largeur(a[1]) + largeur(b[1])) / 2 + 8 for a, b in zip(q, q[1:]))
    if serre(marques):
        if continu:
            px, tx = graduations(xs[ordre[0]], xs[ordre[-1]], 6)
            marques = [(X(v), ecrire(v, px, lang, annee=True)) for v in tx]
        saut = next((k for k in range(1, n + 1) if not serre(marques[::k])), 1)
        marques = marques[::saut]
    dessin += [texte(min(max(x, largeur(t) / 2), L - largeur(t) / 2), bas + 17, t, "middle", doux=True) for x, t in marques]
    fin = bas + 22
    if o["abscisse"]:
        dessin.append(texte((x0 + x1) / 2, bas + 34, o["abscisse"], "middle", doux=True))
        fin = bas + 39
    if repere:
        y = Y(repere[0])
        dessin.append(f'<line x1="{x0:.1f}" y1="{y:.1f}" x2="{x1:.1f}" y2="{y:.1f}" stroke="currentColor" stroke-width="1.3" stroke-dasharray="4 3"/>')
        l = largeur(repere[1])      # son nom en haut à droite, hors des courbes
        dessin += [f'<line x1="{L - l - 24:.1f}" y1="7" x2="{L - l - 6:.1f}" y2="7" stroke="currentColor" stroke-width="1.3" stroke-dasharray="4 3"/>',
                   texte(L, 11, repere[1], "end", doux=True)]
    bouts = []
    for k, s in enumerate(series):
        c, points = encre(o["teintes"][k]), [(X(xs[i]), Y(cases[i][k][0]), i) for i in ordre if cases[i][k][0] is not None]
        trace, leve = "", True     # une case vide lève le crayon
        for i in ordre:
            v = cases[i][k][0]
            if v is not None:
                trace += f'{"M" if leve else "L"}{X(xs[i]):.1f} {Y(v):.1f}'
            leve = v is None
        dessin.append(f'<path d="{trace}" fill="none" stroke="{c}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>')
        if len(points) <= 24:
            dessin += [f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="{c}"><title>{html.escape((s + ", " if m > 1 else "") + noms[i] + " : " + cases[i][k][1])}</title></circle>'
                       for x, y, i in points]
        bouts.append([points[-1][1], s, c])
    if m > 1:       # le nom de chaque série au bout de sa courbe, écartés de 15 px au moins
        bouts.sort(key=lambda b: b[0])
        for a, b in zip(bouts, bouts[1:]):
            b[0] = max(b[0], a[0] + 15)
        trop = max(0, bouts[-1][0] - bas)
        for i in range(m - 1, -1, -1):
            bouts[i][0] = min(bouts[i][0], bas - 15 * (m - 1 - i)) if trop else bouts[i][0]
        for y, s, c in bouts:
            dessin += [f'<rect x="{x1 + 6:.1f}" y="{y - 1.5:.1f}" width="10" height="3" fill="{c}"/>', texte(x1 + 21, y + 4.2, s)]
    return dessin, fin


def dessiner(attrs, table, lang, tirage, avis, erreurs):
    """Une <table> devient une <figure> ; None si elle ne se trace pas (l'erreur est dite et le tableau reste)."""
    opt = lambda n: html.unescape(attrs.get("data-" + n) or attrs.get(n) or "").strip()
    balise = re.match(r"<table\b([^>]*)>", table)
    leg = re.search(r"<caption\b[^>]*>(.*?)</caption>", table, re.S)
    legende = re.sub(r"^<p>(.*)</p>$", r"\1", leg.group(1).strip(), flags=re.S) if leg else opt("titre").replace("'", "’")
    ident = (re.search(r'\bid="([^"]+)"', balise.group(1)) or [None, attrs.get("id", "")])[1]
    reste = re.search(r"\s*\{#([\w:.-]+)[^{}]*\}\s*$", legende)     # pandoc d'avant 3.2 laisse « {#fig-id} » dans la légende
    if reste:
        legende, ident = legende[:reste.start()], ident or reste.group(1)
    nom = ident or texte_nu(legende)[:40] or "sans légende"

    def faute(quoi):
        erreurs.append(f"graphique ({nom}) : {quoi}")

    if not legende:
        avis.append(f"graphique ({nom}) sans légende : sous le tableau, une ligne « : Légende. {{#fig-id}} »")
    if 'class="math' in re.sub(r"<caption\b.*?</caption>", "", table, flags=re.S):
        avis.append(f"graphique ({nom}) : pas de formule dans les cases, écrire en Unicode (« χ₁₂ »)")
    lignes = [[texte_nu(c) for c in re.findall(r"<t[hd]\b[^>]*>(.*?)</t[hd]>", l, re.S)] for l in re.findall(r"<tr\b[^>]*>(.*?)</tr>", table, re.S)]
    if len(lignes) < 2 or len(lignes[0]) < 2:
        return faute("il faut une ligne d'en-tête, une colonne de noms et au moins une colonne de chiffres")
    tete, donnees = lignes[0], [l + [""] * (len(lignes[0]) - len(l)) for l in lignes[1:]]
    cases = []
    for l in donnees:
        cases.append([])
        for c in l[1:]:
            v, douteux = lire(c, lang)
            if douteux:
                avis.append(f"graphique ({nom}) : « {c} » contient plusieurs nombres, " + ("illisible" if v is None else "le premier est tracé") + " ; un seul par case")
            elif v is None and not ABSENT.fullmatch(re.sub(r"[\u00a0\u202f]", " ", c)):
                avis.append(f"graphique ({nom}) : « {c} » n'est pas un nombre, rien n'est tracé (donnée absente : « n. d. » ou une case vide)")
            cases[-1].append((v, c))
    series = tete[1:]
    vides = [s for k, s in enumerate(series) if all(l[k][0] is None for l in cases)]
    if vides:
        return faute("colonne sans aucun nombre : " + ", ".join(f"« {s} »" for s in vides))
    genre = opt("type") or "barres"
    if genre not in ("barres", "courbes"):
        return faute(f"type « {genre} » inconnu : barres ou courbes")
    choix = opt("couleurs").split()
    inconnues = [c for c in choix if c not in COULEURS]
    if inconnues:
        return faute(f"couleur inconnue « {inconnues[0]} » : " + ", ".join(COULEURS))
    par_ligne = genre == "barres" and len(series) == 1 and len(choix) > 1
    voulu = len(donnees) if par_ligne else len(series)
    if choix and len(choix) != voulu:
        return faute(f"{len(choix)} couleurs pour {voulu} " + ("lignes" if par_ligne else "séries"))
    suite = suite_couleurs(tirage)
    suite += [c for c in COULEURS if c not in suite and c in ("cyan", "gris", "encre")]
    if voulu > len(suite) and not choix:
        return faute(f"{voulu} séries, {len(suite)} au plus : regrouper ou couper en deux graphiques")
    repere = None
    if opt("repere"):
        r = re.fullmatch(r"([^:]*\d[^:]*?)\s*(?::\s*(.*))?", opt("repere"))
        v = lire(r.group(1), lang)[0] if r else None
        if v is None:
            return faute(f"repere « {opt('repere')} » illisible : repere=\"1 : la population générale\"")
        repere = (v, f"{r.group(1)}{' : ' if lang == 'fr' else ': '}{r.group(2)}" if r.group(2) else r.group(1))
    o = {"unite": opt("unite"), "repere": repere, "teintes": choix or suite[:voulu], "par_ligne": par_ligne, "lang": lang, "abscisse": tete[0]}
    dessin, h = (barres if genre == "barres" else courbes)([l[0] for l in donnees], series, cases, o)
    # texte de remplacement : la légende, puis les chiffres
    dit = [l[0] + " : " + ", ".join((f"{s} " if len(series) > 1 else "") + c for s, c in zip(series, l[1:]) if c) for l in donnees]
    alt = " ".join(x for x in (texte_nu(legende), f"({o['unite']})" if o["unite"] else "", " ; ".join(dit)) if x)
    return (f'<figure{f""" id="{ident}" """.rstrip() if ident else ""} class="graphique">\n<svg viewBox="0 0 {L} {h:.0f}" width="560" role="img" aria-label="{html.escape(alt)}">\n'
            + "\n".join(dessin) + "\n</svg>" + (f"\n<figcaption>{legende}</figcaption>" if legende else "") + "</figure>")


def poser(corps, lang, tirage, avis, erreurs, fin_balise, attributs):
    """Chaque tableau d'un bloc « ::: graphique » devient une figure ; le reste du bloc est gardé à sa place."""
    for m in reversed(list(re.finditer(r'<div\b([^>]*\bclass="(?:[^"]*\s)?graphique(?:\s[^"]*)?"[^>]*)>', corps))):
        fin = fin_balise(corps, m.end(), "div")
        if not fin:
            continue
        dedans, attrs = corps[m.end():fin[0]], attributs(m.group(1))
        if "<table" not in dedans:
            erreurs.append("bloc « ::: graphique » sans tableau : y écrire un tableau Markdown, puis « : Légende. {#fig-id} »")
            continue
        dedans = re.sub(r"<table\b.*?</table>", lambda t: dessiner(attrs, t.group(0), lang, tirage, avis, erreurs) or t.group(0), dedans, flags=re.S)
        corps = corps[:m.start()] + dedans.strip() + corps[fin[1]:]
    return corps
