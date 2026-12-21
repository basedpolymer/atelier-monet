#!/usr/bin/env python3
"""/tokens : la consommation de Claude Code en page cassetin, dans le panneau de vitrine.

    python3 tokens.py [JOURS] [--sans-ouvrir]

Lit ccusage (bunx, sinon npx) en JSON : par jour et par modèle sur JOURS jours (14 par défaut), par session, le mois
en cours et le bloc de 5 h actif. Écrit tokens.md dans le cache (~/.cache/atelier-vitrine/tokens, ou
$XDG_CACHE_HOME), puis le construit avec cassetin.py et l'ouvre (vitrine s'il est là, sinon le navigateur).
Montants : ceux de ccusage, au tarif de l'API. La télémétrie de ccusage est coupée (CCUSAGE_TELEMETRY_DISABLED).
"""
import datetime as dt
import glob
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

# couleur fixe par famille de modèle (jamais par rang) ; ordre d'empilement du graphique
FAMILLES = [("opus", "var(--bleu)"), ("fable", "var(--violet)"), ("sonnet", "var(--orange)"),
            ("haiku", "var(--vert)")]
AUTRES = "var(--gris)"

# couverture sur mesure (cassetin, bloc ::: couverture) : VITRINE_TOKENS_COUVERTURE=jetons|cache|fenetre|flux|non
# jetons : une colonne de jetons par jour, le jour le plus cher à l'encre ; cache : beaucoup de cache lu, peu
# d'écrit, une sortie courte ; fenetre : le bloc de 5 h en cinq arcs, l'heure en cours ; flux : les entrées
# convergent vers une sortie.
MOTIFS = {
    'jetons': (
        '<svg viewBox="0 0 200 200"><path d="M18.0 184.0h0M18.0 169.5h0M18.0 155.0h0M30.6 184.0h0M30.6 169.5h0M30.6 155.0h0M30.6 140.5h0M30.6 126.0h0M43.2 184.0h0M43.2 169.5h0M43.2 155.0h0M43.2 140.5h0M55.8 184.0h0M55.8 169.5h0M55.8 155.0h0M55.8 140.5h0M55.8 126.0h0M55.8 111.5h0M55.8 97.0h0M68.5 184.0h0M68.5 169.5h0M68.5 155.0h0M68.5 140.5h0M68.5 126.0h0M68.5 111.5h0M81.1 184.0h0M81.1 169.5h0M81.1 155.0h0M81.1 140.5h0M81.1 126.0h0M81.1 111.5h0M81.1 97.0h0M81.1 82.5h0M81.1 68.0h0M93.7 184.0h0M93.7 169.5h0M93.7 155.0h0M93.7 140.5h0M93.7 126.0h0M106.3 184.0h0M106.3 169.5h0M106.3 155.0h0M106.3 140.5h0M106.3 126.0h0M106.3 111.5h0M106.3 97.0h0M106.3 82.5h0M131.5 184.0h0M131.5 169.5h0M131.5 155.0h0M131.5 140.5h0M131.5 126.0h0M131.5 111.5h0M144.2 184.0h0M144.2 169.5h0M144.2 155.0h0M144.2 140.5h0M156.8 184.0h0M156.8 169.5h0M156.8 155.0h0M156.8 140.5h0M156.8 126.0h0M156.8 111.5h0M156.8 97.0h0M169.4 184.0h0M169.4 169.5h0M169.4 155.0h0M169.4 140.5h0M169.4 126.0h0M169.4 111.5h0M169.4 97.0h0M169.4 82.5h0M169.4 68.0h0M169.4 53.5h0M182.0 184.0h0M182.0 169.5h0M182.0 155.0h0M182.0 140.5h0M182.0 126.0h0M182.0 111.5h0M182.0 97.0h0M182.0 82.5h0" stroke="currentColor" stroke-width="7" stroke-linecap="round"/><path d="M118.9 184.0h0M118.9 169.5h0M118.9 155.0h0M118.9 140.5h0M118.9 126.0h0M118.9 111.5h0M118.9 97.0h0M118.9 82.5h0M118.9 68.0h0M118.9 53.5h0M118.9 39.0h0" stroke="var(--ca)" stroke-width="7" stroke-linecap="round"/></svg>'),
    'cache': (
        '<svg viewBox="0 0 200 200"><path d="M16 16H184M16 24H184M16 32H184M16 40H184M16 48H184M16 56H184M16 64H184M16 72H184M16 80H184M16 88H184M16 96H184M16 104H184M16 112H184M16 128H184M16 152H184" stroke="var(--cd)" stroke-width="2.5" stroke-linecap="round"/><path d="M16 120H145M16 136H139M16 144H136" stroke="currentColor" stroke-width="3" stroke-linecap="round"/><path d="M16 184H66" stroke="var(--ca)" stroke-width="6" stroke-linecap="round"/></svg>'),
    'fenetre': (
        '<svg viewBox="0 0 200 200"><path d="M105.4 22.2A78 78 0 0 1 172.3 70.8M175.7 81.1A78 78 0 0 1 150.1 159.8M141.3 166.1A78 78 0 0 1 58.7 166.1" fill="none" stroke="currentColor" stroke-width="10" stroke-linecap="round"/><path d="M49.9 159.8A78 78 0 0 1 24.3 118.9" fill="none" stroke="var(--ca)" stroke-width="10" stroke-linecap="round"/><path d="M24.3 118.9A78 78 0 0 1 24.3 81.1M27.7 70.8A78 78 0 0 1 94.6 22.2" fill="none" stroke="var(--cd)" stroke-width="10" stroke-linecap="round"/><path d="M100.0 46.0h0M111.2 47.2h0M122.0 50.7h0M131.7 56.3h0M140.1 63.9h0M146.8 73.0h0M151.4 83.3h0M153.7 94.4h0M153.7 105.6h0M151.4 116.7h0M146.8 127.0h0M140.1 136.1h0M131.7 143.7h0M122.0 149.3h0M111.2 152.8h0M100.0 154.0h0M88.8 152.8h0M78.0 149.3h0M68.3 143.7h0M59.9 136.1h0M53.2 127.0h0M48.6 116.7h0M46.3 105.6h0M46.3 94.4h0M48.6 83.3h0M53.2 73.0h0M59.9 63.9h0M68.3 56.3h0M78.0 50.7h0M88.8 47.2h0" stroke="var(--cd)" stroke-width="3" stroke-linecap="round"/><circle cx="100" cy="100" r="6" fill="currentColor"/></svg>'),
    'flux': (
        '<svg viewBox="0 0 200 200"><path d="M12 14.0C96 14.0 120 100 172 100M12 24.8C96 24.8 120 100 172 100M12 35.5C96 35.5 120 100 172 100M12 57.0C96 57.0 120 100 172 100M12 67.8C96 67.8 120 100 172 100M12 78.5C96 78.5 120 100 172 100M12 89.2C96 89.2 120 100 172 100M12 110.8C96 110.8 120 100 172 100M12 121.5C96 121.5 120 100 172 100M12 132.2C96 132.2 120 100 172 100M12 153.8C96 153.8 120 100 172 100M12 164.5C96 164.5 120 100 172 100M12 175.2C96 175.2 120 100 172 100M12 186.0C96 186.0 120 100 172 100" fill="none" stroke="var(--cd)" stroke-width="1.5"/><path d="M12 46.2C96 46.2 120 100 172 100M12 100.0C96 100.0 120 100 172 100M12 143.0C96 143.0 120 100 172 100" fill="none" stroke="currentColor" stroke-width="2.5"/><circle cx="176" cy="100" r="11" fill="var(--ca)"/></svg>'),
}


def erreur(msg):
    print(f"tokens : {msg}", file=sys.stderr)
    sys.exit(1)


def ccusage_cmd():
    if shutil.which("bunx"):
        return ["bunx", "ccusage"]
    bun = Path.home() / ".bun/bin/bunx"
    if bun.exists():
        return [str(bun), "ccusage"]
    if shutil.which("npx"):
        return ["npx", "-y", "ccusage"]
    erreur("ni bunx ni npx : installer bun (https://bun.sh) pour lancer ccusage")


def lancer_tout(requetes, hote=None):
    """Lance les requêtes ccusage en parallèle, ici ou sur un hôte ssh ; renvoie leurs JSON (None si échec)."""
    env = dict(os.environ, CCUSAGE_TELEMETRY_DISABLED="1", DO_NOT_TRACK="1", NO_COLOR="1")
    if hote:
        ssh = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", hote]
        # zsh, bash (Mac, Linux) ou PowerShell (Windows) : une seule ligne comprise des deux
        pre = ("$env:CCUSAGE_TELEMETRY_DISABLED=1; $env:NO_COLOR=1; " if shell_distant(hote) == "pwsh"
               else "CCUSAGE_TELEMETRY_DISABLED=1 NO_COLOR=1 ")
        cmds = {k: ssh + [pre + "bunx ccusage " + " ".join(a)] for k, a in requetes.items()}
    else:
        cmds = {k: ccusage_cmd() + a for k, a in requetes.items()}
    procs = {k: subprocess.Popen(c, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env,
                                 encoding="utf-8", errors="replace")
             for k, c in cmds.items()}
    res = {}
    for k, p in procs.items():
        try:
            out, err = p.communicate(timeout=300)
        except subprocess.TimeoutExpired:
            p.kill()
            out, err = "", "délai dépassé"
        try:
            res[k] = json.loads(out[out.find("{"):]) if p.returncode == 0 and "{" in out else None
        except json.JSONDecodeError:
            res[k] = None
        if res[k] is None:
            ou = f" sur {hote}" if hote else ""
            print(f"tokens : ccusage {' '.join(requetes[k])}{ou} a échoué : {err.strip()[:300]}", file=sys.stderr)
    return res


_SHELLS = {}


def shell_distant(hote):
    """« pwsh » si le shell ssh de l'hôte est PowerShell (Windows), sinon « sh »."""
    if hote not in _SHELLS:
        r = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", hote, "echo $PSVersionTable"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        _SHELLS[hote] = "pwsh" if "PSVersion" in r.stdout else "sh"
    return _SHELLS[hote]


def fusionner(local, distants):
    """Ajoute les jours, sessions et mois des hôtes distants aux données locales ; garde la part de chaque machine."""
    machines = {"ce Mac" if sys.platform == "darwin" else "cette machine": local}
    machines.update(distants)
    parts = {}
    for nom, d in machines.items():
        parts[nom] = sum(j["totalCost"] for j in (d.get("jours") or {}).get("daily", []))
    jours = {}
    for nom, d in machines.items():
        for j in (d.get("jours") or {}).get("daily", []):
            a = jours.setdefault(j["date"], dict(date=j["date"], totalCost=0, totalTokens=0, outputTokens=0,
                                                 modelsUsed=[], modelBreakdowns=[]))
            a["totalCost"] += j["totalCost"]
            a["totalTokens"] += j["totalTokens"]
            a["outputTokens"] += j["outputTokens"]
            a["modelsUsed"] = sorted(set(a["modelsUsed"]) | set(j.get("modelsUsed", [])))
            a["modelBreakdowns"] += j.get("modelBreakdowns", [])
    sessions = []
    for nom, d in machines.items():
        for s_ in (d.get("sessions") or {}).get("sessions", []):
            if nom in distants:
                s_ = dict(s_, machine=nom)
            sessions.append(s_)
    mois = {}
    for d in machines.values():
        for m_ in (d.get("mois") or {}).get("monthly", []):
            mois[m_["month"]] = mois.get(m_["month"], 0) + m_["totalCost"]
    return {"jours": {"daily": sorted(jours.values(), key=lambda j: j["date"])},
            "sessions": {"sessions": sessions},
            "mois": {"monthly": [dict(month=k, totalCost=v) for k, v in sorted(mois.items())]},
            "bloc": local.get("bloc"),
            "machines": parts if distants else {}}


def cassetin_py():
    ici = Path(__file__).resolve()
    candidats = [os.environ.get("CASSETIN_PY", ""),
                 str(Path.home() / ".claude/skills/cassetin/cassetin.py"),
                 str(ici.parents[3] / "cassetin/skills/page/cassetin.py")]   # même dépôt (--plugin-dir)
    # du cache, la version la plus haute (l'ancienne y reste quelques jours après une mise à jour)
    cache = sorted(glob.glob(str(Path.home() / ".claude/plugins/cache/*/cassetin/*/skills/page/cassetin.py")),
                   key=lambda c: [int(n) for n in re.findall(r"\d+", Path(c).parents[2].name)], reverse=True)
    for c in candidats + cache:
        if c and Path(c).is_file():
            return c
    return None


# ---------------------------------------------------------------- mise en forme

def dollars(x, signe="&#36;"):
    """Montant à la française ; le signe en entité : pandoc lirait deux « $ » comme une formule."""
    if x >= 100:
        s = f"{x:,.0f}"
    else:
        s = f"{x:,.2f}"
    return s.replace(",", "\u202f").replace(".", ",") + "\u00a0" + signe


def millions(n):
    if n >= 1e9:
        return f"{n / 1e9:.2f}".replace(".", ",") + "\u00a0G"
    if n >= 1e6:
        return f"{n / 1e6:.1f}".replace(".", ",") + "\u00a0M"
    return f"{n / 1e3:.0f}\u00a0k"


def pourcent(x):
    return f"{x * 100:.0f}\u00a0%"


def modele(nom):
    m = re.fullmatch(r"claude-([a-z]+)-(\d+)(?:-(\d{1,2}))?(?:-\d{8})?", nom or "")
    if m:
        return f"{m.group(1).capitalize()} {m.group(2)}" + (f".{m.group(3)}" if m.group(3) else "")
    return nom or "?"


def famille(nom):
    """Série du graphique : la famille (Opus, Fable…), une couleur chacune ; les tableaux gardent les versions."""
    for fam, _ in FAMILLES:
        if fam in (nom or "").lower():
            return fam.capitalize()
    return "Autres"


def couleur(nom):
    for fam, c in FAMILLES:
        if fam in (nom or "").lower():
            return c
    return AUTRES


def rang_famille(nom):
    for i, (fam, _) in enumerate(FAMILLES):
        if fam in (nom or "").lower():
            return i
    return len(FAMILLES)


HOME_CODE = re.sub(r"[^A-Za-z0-9]", "-", str(Path.home()))


def projet(chemin, regrouper=False):
    """Nom lisible d'un dossier de projet tel que Claude Code l'encode (« -Users-x-Documents-M2SU »)."""
    c = chemin or "?"
    if "-scratchpad" in c:
        reste = c.split("-scratchpad", 1)[1].lstrip("-")
        return "brouillons d'agents" if regrouper or not reste else f"brouillon : {reste}"
    if "-Claude-scratch-workspaces-" in c:
        return "app de bureau (brouillons)"
    if c == HOME_CODE:
        return "~ (dossier personnel)"
    if c.startswith(HOME_CODE + "-"):
        return "~/" + c[len(HOME_CODE) + 1:]
    w = re.fullmatch(r"[A-Za-z]--Users-[^-]+(?:-(.*))?", c)      # Windows : C:\Users\nom\…
    if w:
        return "~/" + w.group(1) if w.group(1) else "~ (dossier personnel)"
    return c


def nom_projet(s, regrouper=False):
    p = projet(s["projectPath"], regrouper)
    return f"{s['machine']} : {p}" if s.get("machine") else p


def jour(j):
    return f"{['lun.', 'mar.', 'mer.', 'jeu.', 'ven.', 'sam.', 'dim.'][j.weekday()]} {j:%d/%m}"


def heure_locale(iso):
    return dt.datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone()


def duree(debut, fin):
    s = (heure_locale(fin) - heure_locale(debut)).total_seconds()
    if s >= 86400:
        return f"{s / 86400:.0f}\u00a0j"
    h, m = int(s // 3600), int(s % 3600 // 60)
    return f"{h}\u00a0h\u00a0{m:02d}" if h else f"{m}\u00a0min"


# ---------------------------------------------------------------- graphique

def graphique(jours, series):
    """Barres empilées par modèle, une par jour. jours : liste de dates ; series : {date: {modèle: coût}}."""
    modeles = sorted({m for d in series.values() for m in d}, key=lambda m: (rang_famille(m), m))
    totaux = [sum(series.get(j, {}).values()) for j in jours]
    haut = max(totaux) if totaux and max(totaux) > 0 else 1
    pas = 1
    for k in range(-1, 6):
        for b in (1, 2, 5):
            if haut / (b * 10 ** k) <= 5:
                pas = b * 10 ** k
                break
        else:
            continue
        break
    plafond = pas * (int(haut / pas) + 1)
    L, H, g, d, h, b = 680, 300, 52, 10, 18, 70
    pw, ph = L - g - d, H - h - b
    fente = pw / len(jours)
    larg = min(34, fente * 0.62)
    y = lambda v: h + ph - v / plafond * ph
    o = [f'<svg viewBox="0 0 {L} {H}" role="img" aria-label="Coût par jour et par modèle, du {jours[0]:%d/%m} '
         f'au {jours[-1]:%d/%m} ; maximum {dollars(haut)}">']
    v = 0
    while v <= plafond + 1e-9:
        o.append(f'<line x1="{g}" x2="{L - d}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="var(--trait)" '
                 f'stroke-width="{1 if v == 0 else 0.5}"/>')
        o.append(f'<text x="{g - 6}" y="{y(v) + 4:.1f}" text-anchor="end" font-size="11">'
                 f'{dollars(v) if pas < 1 else dollars(v).replace(",00", "")}</text>')
        v += pas
    tous = max(1, -(-len(jours) // 16))
    imax = totaux.index(max(totaux)) if totaux else -1
    for i, j in enumerate(jours):
        x = g + i * fente + (fente - larg) / 2
        base = 0
        for m in modeles:
            c = series.get(j, {}).get(m, 0)
            if c <= 0:
                continue
            o.append(f'<rect x="{x:.1f}" y="{y(base + c):.1f}" width="{larg:.1f}" '
                     f'height="{max(0.5, y(base) - y(base + c)):.1f}" fill="{couleur(m)}" stroke="var(--papier)" '
                     f'stroke-width="1.5"><title>{j:%d/%m} · {m} : {dollars(c)}</title></rect>')
            base += c
        if i % tous == 0 or i == len(jours) - 1:
            o.append(f'<text x="{x + larg / 2:.1f}" y="{h + ph + 16}" text-anchor="middle" font-size="11">'
                     f'{j:%d/%m}</text>')
        if totaux[i] > 0 and (i == imax or i == len(jours) - 1):
            o.append(f'<text x="{x + larg / 2:.1f}" y="{y(totaux[i]) - 5:.1f}" text-anchor="middle" '
                     f'font-size="11">{dollars(totaux[i])}</text>')
    lx = g
    for m in modeles:
        o.append(f'<rect x="{lx}" y="{H - 24}" width="12" height="12" rx="2" fill="{couleur(m)}"/>')
        o.append(f'<text x="{lx + 17}" y="{H - 14}" font-size="12">{m}</text>')
        lx += 30 + 8 * len(m)
    o.append("</svg>")
    return "\n".join(o)


# ---------------------------------------------------------------- page

def page(n_jours, donnees):
    auj = dt.date.today()
    jours = [auj - dt.timedelta(days=k) for k in range(n_jours - 1, -1, -1)]
    daily = {dt.date.fromisoformat(d["date"]): d for d in (donnees["jours"] or {}).get("daily", [])}
    series = {}
    for j, d in daily.items():
        for mb in d.get("modelBreakdowns", []):
            f_ = series.setdefault(j, {})
            f_[famille(mb["modelName"])] = f_.get(famille(mb["modelName"]), 0) + mb["cost"]
    total = sum(d["totalCost"] for j, d in daily.items() if j >= jours[0])

    par_modele = {}
    for j, d in daily.items():
        if j < jours[0]:
            continue
        for mb in d.get("modelBreakdowns", []):
            a = par_modele.setdefault(mb["modelName"], dict(cout=0, lu=0, ecrit=0, entree=0, sortie=0))
            a["cout"] += mb["cost"]
            a["lu"] += mb["cacheReadTokens"]
            a["ecrit"] += mb["cacheCreationTokens"]
            a["entree"] += mb["inputTokens"]
            a["sortie"] += mb["outputTokens"]

    sessions = [s for s in (donnees["sessions"] or {}).get("sessions", [])
                if heure_locale(s["lastActivity"]).date() >= jours[0]]
    par_projet = {}
    for s in sessions:
        p = par_projet.setdefault(nom_projet(s, regrouper=True), dict(n=0, cout=0))
        p["n"] += 1
        p["cout"] += s["totalCost"]

    f = lambda j: f"{j.day}\u00a0{['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.'][j.month - 1]}"
    motif = os.environ.get("VITRINE_TOKENS_COUVERTURE", "jetons").strip().lower()
    L = ["---",
         "titre: ccusage : consommation de Claude Code",
         "marque: bilan",
         "court: Tokens",
         f"soustitre: Où part le coût, du {f(jours[0])} au {f(jours[-1])}",
         f"date: {auj.isoformat()}",
         "description: Coût de Claude Code par jour, par modèle, par projet et par session, lu par ccusage.",
         "tirage: #00838a",
         "plan: non",
         "prive: oui"]
    if motif in MOTIFS:
        L += ["couverture: claire"]
    L += ["---", ""]
    if motif in MOTIFS:
        L += ["::: couverture", MOTIFS[motif], ":::", ""]

    chapeau = [f"Sur {n_jours} jours, **{dollars(total)}** au tarif de l'API, soit {dollars(total / n_jours)} par jour "
               f"en moyenne."]
    if par_modele and total > 0:
        m1, a1 = max(par_modele.items(), key=lambda kv: kv[1]["cout"])
        chapeau.append(f"{modele(m1)} en prend {pourcent(a1['cout'] / total)}.")
    if par_projet:
        p1, a1 = max(par_projet.items(), key=lambda kv: kv[1]["cout"])
        sp = sum(a["cout"] for a in par_projet.values())
        if sp > 0:
            chapeau.append(f"Premier projet : `{p1}` ({pourcent(a1['cout'] / sp)} du coût des sessions).")
    machines = donnees.get("machines") or {}
    if len(machines) > 1 and sum(machines.values()) > 0:
        tm = sum(machines.values())
        chapeau.append("Par machine : " + ", ".join(f"{n} {pourcent(v / tm)}" for n, v in
                                                     sorted(machines.items(), key=lambda kv: -kv[1])) + ".")
    mois = (donnees["mois"] or {}).get("monthly", [])
    if mois:
        chapeau.append(f"Depuis le début du mois : {dollars(mois[-1]['totalCost'])}.")
    L += ["::: chapeau", " ".join(chapeau), "", "Montants calculés par ccusage d'après les journaux de Claude Code, "
          "au tarif de l'API : un abonnement ne les facture pas, ils disent où part la consommation. Le pourcentage "
          "réel des limites (5 h, semaine) est dans la barre d'état.", ":::", ""]

    # bloc de 5 h
    blocs = [b for b in (donnees["bloc"] or {}).get("blocks", []) if b.get("isActive")]
    L += ["## Bloc de 5 h en cours", ""]
    if blocs:
        b = blocs[0]
        deb, fin = heure_locale(b["startTime"]), heure_locale(b["endTime"])
        ligne = (f"Ouvert à {deb:%H:%M}, fermé à {fin:%H:%M} : {dollars(b['costUSD'])} jusqu'ici "
                 f"({millions(b['totalTokens'])} tokens, {', '.join(modele(m) for m in b.get('models', []))})")
        br = b.get("burnRate") or {}
        pr = b.get("projection") or {}
        if br.get("costPerHour"):
            ligne += f", au rythme de {dollars(br['costPerHour'])} de l'heure"
        if pr.get("totalCost") is not None:
            ligne += f" ; à ce rythme, {dollars(pr['totalCost'])} à la fin du bloc"
        L += [ligne + ".", ""]
    else:
        L += ["Aucun bloc actif : pas d'activité depuis plus de 5 h.", ""]

    # par jour
    L += ["## Par jour", "", "::: large", '<figure id="fig-jours">', graphique(jours, series),
          f"<figcaption>Coût par jour et par famille de modèles, du {f(jours[0])} au {f(jours[-1])} ; le survol d'un segment "
          "donne son montant.</figcaption>", "</figure>", ":::", ""]
    L += ["::: large", "| Jour | Coût | Tokens | Sortie | Modèles |", "|---|--:|--:|--:|---|"]
    for j in reversed(jours):
        d = daily.get(j)
        if not d:
            L.append(f"| {jour(j)} | — | — | — | |")
            continue
        mods = ", ".join(modele(m) for m in sorted(d.get("modelsUsed", []), key=lambda m: (rang_famille(m), m)))
        L.append(f"| {jour(j)} | {dollars(d['totalCost'])} | {millions(d['totalTokens'])} | "
                 f"{millions(d['outputTokens'])} | {mods} |")
    L += ["", ": Chaque jour, du plus récent au plus ancien (tokens : entrée, cache et sortie). {#tab-jours}", ":::", ""]

    # par modèle
    L += ["## Par modèle", "",
          "La lecture du cache fait l'essentiel des tokens ; la sortie et l'écriture du cache, bien moins nombreuses, "
          "coûtent chacune plus cher par token.", "",
          "::: large", "| Modèle | Coût | Part | Cache lu | Cache écrit | Entrée | Sortie |", "|---|--:|--:|--:|--:|--:|--:|"]
    for m, a in sorted(par_modele.items(), key=lambda kv: -kv[1]["cout"]):
        L.append(f"| {modele(m)} | {dollars(a['cout'])} | {pourcent(a['cout'] / total if total else 0)} | "
                 f"{millions(a['lu'])} | {millions(a['ecrit'])} | {millions(a['entree'])} | {millions(a['sortie'])} |")
    L += ["", f": Coût et tokens par modèle sur {n_jours} jours. {{#tab-modeles}}", ":::", ""]

    # par projet
    sp = sum(a["cout"] for a in par_projet.values())
    L += ["## Par projet", "", "::: large", "| Projet | Sessions | Coût | Part |", "|---|--:|--:|--:|"]
    for p, a in sorted(par_projet.items(), key=lambda kv: -kv[1]["cout"])[:10]:
        L.append(f"| `{p}` | {a['n']} | {dollars(a['cout'])} | {pourcent(a['cout'] / sp if sp else 0)} |")
    reste = sorted(par_projet.items(), key=lambda kv: -kv[1]["cout"])[10:]
    if reste:
        L.append(f"| {len(reste)} autres | {sum(a['n'] for _, a in reste)} | "
                 f"{dollars(sum(a['cout'] for _, a in reste))} | {pourcent(sum(a['cout'] for _, a in reste) / sp)} |")
    L += ["", ": Sessions actives pendant la période, groupées par dossier de travail. {#tab-projets}", ":::", ""]

    # sessions
    L += ["## Sessions les plus coûteuses", "", "::: large",
          "| Dernière activité | Projet | Durée | Modèles | Coût | Session |", "|---|---|--:|---|--:|---|"]
    for s in sorted(sessions, key=lambda s: -s["totalCost"])[:10]:
        mods = ", ".join(modele(m) for m in sorted(s.get("modelsUsed", []), key=lambda m: (rang_famille(m), m)))
        L.append(f"| {heure_locale(s['lastActivity']):%d/%m %H:%M} | `{nom_projet(s)}` | "
                 f"{duree(s['firstActivity'], s['lastActivity'])} | {mods} | {dollars(s['totalCost'])} | "
                 f"`{s['sessionId'][:8]}` |")
    L += ["", ": Les dix sessions les plus chères de la période (durée : de la première à la dernière activité ; "
          "`claude --resume` et l'identifiant pour en reprendre une). {#tab-sessions}", ":::", ""]

    resume = [f"{dollars(total, '$')} sur {n_jours} jours ({dollars(total / n_jours, '$')}/jour)"]
    if par_modele and total:
        m1, a1 = max(par_modele.items(), key=lambda kv: kv[1]["cout"])
        resume.append(f"{modele(m1)} : {pourcent(a1['cout'] / total)}")
    if par_projet and sp:
        p1, a1 = max(par_projet.items(), key=lambda kv: kv[1]["cout"])
        resume.append(f"premier projet : {p1} ({pourcent(a1['cout'] / sp)})")
    return "\n".join(L), " ; ".join(resume)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    ouvrir = "--sans-ouvrir" not in sys.argv
    try:
        n_jours = max(1, min(90, int(args[0]))) if args else 14
    except ValueError:
        erreur(f"nombre de jours attendu, pas « {args[0]} »")
    auj = dt.date.today()
    debut = auj - dt.timedelta(days=n_jours - 1)
    requetes = {
        "jours": ["claude", "daily", "--json", "--breakdown", "--since", f"{debut:%Y%m%d}"],
        "sessions": ["claude", "session", "--json", "--since", f"{debut:%Y%m%d}"],
        "mois": ["claude", "monthly", "--json", "--since", f"{auj:%Y%m}01"],
        "bloc": ["claude", "blocks", "--json", "--active"],
    }
    # autres machines (ssh, bun installé là-bas) : VITRINE_TOKENS_HOTES="matisse autre" ou --hote=matisse
    hotes = re.split(r"[\s,]+", os.environ.get("VITRINE_TOKENS_HOTES", "").strip())
    hotes += [a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--hote=")]
    hotes = [h for h in dict.fromkeys(hotes) if h]
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor() as ex:
        loc = ex.submit(lancer_tout, requetes)
        dist = {h: ex.submit(lancer_tout, {k: v for k, v in requetes.items() if k != "bloc"}, h) for h in hotes}
        donnees = loc.result()
        distants = {h: f.result() for h, f in dist.items()}
    if donnees["jours"] is None:
        erreur("ccusage n'a rien rendu pour les jours ; rien à montrer")
    distants = {h: d for h, d in distants.items() if d.get("jours")}
    donnees = fusionner(donnees, distants)

    dossier = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "atelier-vitrine" / "tokens"
    dossier.mkdir(parents=True, exist_ok=True)
    source, resume = page(n_jours, donnees)
    md = dossier / "tokens.md"
    md.write_text(source, encoding="utf-8")

    tx = cassetin_py()
    if not tx:
        erreur(f"cassetin.py introuvable (skill cassetin) ; source écrite : {md}")
    cmd = [sys.executable, tx, str(md)] + (["--ouvrir"] if ouvrir else [])
    r = subprocess.run(cmd, capture_output=True, text=True)
    print((r.stdout + r.stderr).strip())
    print(f"résumé : {resume}")
    sys.exit(r.returncode)


if __name__ == "__main__":
    main()
