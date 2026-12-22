"""Mention « page écrite par une IA », dans le style de l'imprimé et dans l'encre de la page (--tirage) :
  - sous le titre, « ◆ Claude Opus 5.6, IA » : losange plein pour une IA, vide pour un humain ; il bouge deux fois, puis au survol ;
  - à la fin, un colophon : une petite gravure, qui a écrit, comment (`ia-detail:`), et si un humain a relu.
En-tête : `ia:` (options.md). Sert aussi aux pages qui n'ont pas cassetin :

    from ia import badge, colophon, metas
    mention, style = badge("duo", "basedpolymer et Claude", "fr")

Rien d'autre à charger : le colophon porte son style.
"""
import html
import json
import re

CYCLES = 2

# mode : valeur de la balise ai-disclosure, type schema.org
MODES = {
    "oui": ("ai-generated", "TrainedAlgorithmicMedia"),
    "sous-agents": ("ai-generated", "TrainedAlgorithmicMedia"),
    "relu": ("ai-generated", "TrainedAlgorithmicMedia"),
    "verifie": ("ai-generated", "TrainedAlgorithmicMedia"),
    "duo": ("ai-assisted", "CompositeWithTrainedAlgorithmicMedia"),
    "main": ("none", ""),
}
# losanges de la ligne d'auteur : p plein (IA), s petit (sous-agent), v vide (humain), d à moitié (les deux)
LOSANGES = {"oui": "p", "sous-agents": "pss", "relu": "pv", "verifie": "pp", "duo": "d", "main": "v"}
# gravures du colophon, 24 × 24 : le trait du texte, l'encre de la page (e), une forme pleine qui en cache une autre (opaque)
GRAVURES = {
    "oui": '<path d="M12 21.5 7.2 12.2 12 2.5l4.8 9.7z"/><path d="M12 2.5v8.2"/><path class="e" d="m12 10.7 1.7 1.7-1.7 1.7-1.7-1.7z"/><path d="M8.6 15h6.8"/>',
    "sous-agents": '<path class="e" d="m12 2.5 3.2 3.2L12 8.9 8.8 5.7z"/><path d="M12 8.9v6.3M12 11.5H4.8v3.7M12 11.5h7.2v3.7"/><path d="m4.8 15.2 2.3 2.3-2.3 2.3-2.3-2.3zM12 15.2l2.3 2.3-2.3 2.3-2.3-2.3zM19.2 15.2l2.3 2.3-2.3 2.3-2.3-2.3z"/>',
    "relu": '<circle cx="6.6" cy="13.5" r="4.1"/><circle cx="17.4" cy="13.5" r="4.1"/><path d="M10.6 12.6c.8-.9 2-.9 2.8 0M2.6 12.3 4 6.5M21.4 12.3 20 6.5"/><path class="e" d="m15.7 13.6 1.3 1.4 2.3-2.8"/>',
    "verifie": '<path d="m9 5 7 7-7 7-7-7z"/><path class="e" d="m15 5 7 7-7 7-7-7z"/>',
    "duo": '<g transform="rotate(38 12 12)"><path class="opaque" d="M10.2 1.5h3.6v15.2L12 21.5l-1.8-4.8z"/><path d="M10.2 4.6h3.6M10.2 16.7h3.6"/></g><g transform="rotate(-38 12 12)"><path class="opaque" d="M11.1 1.5h1.8v9.3h-1.8z"/><path class="e" d="M10.4 10.8h3.2l1 4.4-2.6 6.9-2.6-6.9z"/><path d="M12 22v-5.6"/></g>',
    "main": '<path d="M16.8 3.2 20.8 7.2 8.6 19.4 3.4 20.6 4.6 15.4z"/><path d="m14.4 5.6 4 4"/><path class="e" d="m4.6 15.4 4 4"/>',
}
# colophon : la première phrase ({a} : l'auteur), puis la relecture
COLOPHON = {
    "fr": {"oui": "Texte écrit par {a}, une intelligence artificielle", "sous-agents": "Texte écrit par {a}, des intelligences artificielles",
           "relu": "Texte écrit par {a}, une intelligence artificielle,<br>et relu en entier par un humain", "verifie": "Texte écrit par {a}, une intelligence artificielle,<br>et vérifié par une autre",
           "duo": "Page faite par {a}, une intelligence artificielle", "main": "Texte écrit par {a}, sans intelligence artificielle"},
    "en": {"oui": "Text written by {a}, an artificial intelligence", "sous-agents": "Text written by {a}, artificial intelligences",
           "relu": "Text written by {a}, an artificial intelligence,<br>and fully reviewed by a human", "verifie": "Text written by {a}, an artificial intelligence,<br>and checked by another",
           "duo": "Page made by {a}, an artificial intelligence", "main": "Text written by {a}, without artificial intelligence"},
}
COMPOSE = {"fr": ",<br>composé en New Computer Modern", "en": ",<br>set in New Computer Modern"}
NON_RELU = {"fr": "Aucune relecture humaine intégrale n'est déclarée.", "en": "No full human review is declared."}

ENCRE = "--ia-encre:color-mix(in srgb,var(--tirage,currentColor) 62%,var(--encre,currentColor));--ia-fond:var(--fond,light-dark(#f9fafb,#292929))"
STYLE = """.ia-badge{"""+ENCRE+"""}
.ia-los{display:inline-flex;gap:.28em;margin-right:.6em;vertical-align:.08em}
.ia-los i{box-sizing:border-box;width:.56em;height:.56em;rotate:45deg;border:1.2px solid var(--ia-encre);background:linear-gradient(var(--ia-encre),var(--ia-encre)) 0 100%/100% 0 no-repeat;print-color-adjust:exact;-webkit-print-color-adjust:exact}
.ia-los :is(.p,.s){background-size:100% 100%;animation:ia-plein 2.4s ease-in-out CYCLES}
.ia-los .s{width:.4em;height:.4em;align-self:center}
.ia-los .s:nth-child(2){animation-delay:.2s}.ia-los .s:nth-child(3){animation-delay:.4s}
.ia-los .d{background:linear-gradient(135deg,var(--ia-encre) 50%,transparent 50%);animation:ia-tour 2.4s ease-in-out CYCLES}
.ia-badge:hover :is(.p,.s){animation:ia-plein-s 2.4s ease-in-out infinite}
.ia-badge:hover .d{animation:ia-tour-s 2.4s ease-in-out infinite}
@keyframes ia-plein{0%{background-size:100% 0}45%,100%{background-size:100% 100%}}
@keyframes ia-plein-s{0%{background-size:100% 0}45%,100%{background-size:100% 100%}}
@keyframes ia-tour{40%,100%{rotate:405deg}}
@keyframes ia-tour-s{40%,100%{rotate:405deg}}
@media (prefers-reduced-motion:reduce){.ia-badge .ia-los i{animation:none}}"""
STYLE = STYLE.replace("CYCLES", str(CYCLES))
STYLE_COLOPHON = """.ia-colophon{"""+ENCRE+""";max-width:36em;margin:1.1em auto 2em;padding:0 1.25rem;text-align:center;font-size:.9rem;line-height:1.5;color:var(--doux,light-dark(#595959,#a6a6a6));break-inside:avoid}
.ia-colophon svg{display:block;width:2.5rem;height:2.5rem;margin:0 auto .6rem;fill:none;stroke:currentColor;stroke-width:.9;stroke-linejoin:round;stroke-linecap:round}
.ia-colophon .opaque{fill:var(--ia-fond)}
.ia-colophon .e{stroke:var(--ia-encre);fill:color-mix(in srgb,var(--ia-encre) 17%,var(--ia-fond))}
.ia-colophon p{max-width:none;margin:0;font:inherit;font-style:italic;text-align:center;text-indent:0;text-wrap:balance;color:inherit}"""


def nommer(auteur, lang="fr"):
    """« Claude Opus 5.6, IA » ; au milieu d'une phrase, « Claude (IA) et ses sous-agents »."""
    sigle = {"fr": "IA", "en": "AI"}[lang]
    m = re.search(r"Claude(?: [A-Z]\w+ [\d.]+)?", auteur)
    if not m:
        return auteur
    return f"{auteur}, {sigle}" if m.end() == len(auteur) else f"{auteur[:m.end()]} ({sigle}){auteur[m.end():]}"


def verifier(mode):
    mode = {"yes": "oui", "subagents": "sous-agents", "reviewed": "relu", "checked": "verifie", "hand": "main"}.get(mode, mode)
    if mode not in MODES:
        raise ValueError(f"ia: {mode} inconnu ; au choix : {', '.join(MODES)}")
    return mode


def badge(mode, auteur, lang="fr"):
    """(mention, style) : la mention se met dans une ligne de texte, le style après le paragraphe."""
    mode = verifier(mode)
    los = "".join(f'<i class="{c}"></i>' for c in LOSANGES[mode])
    nom = html.escape(auteur if mode == "main" else nommer(auteur, lang if lang in COLOPHON else "fr"), quote=False)
    return f'<span class="ia-badge"><span class="ia-los" aria-hidden="true">{los}</span>{nom}</span>', f"<style>{STYLE}</style>"


def colophon(mode, auteur, lang="fr", detail="", compose=False):
    """La fin de la page. `compose` : dire aussi la police (pages en New Computer Modern). `detail` : phrases en plus, séparées par « | »."""
    mode = verifier(mode)
    lang = lang if lang in COLOPHON else "fr"
    e = lambda t: html.escape(t, quote=False)
    paras = [COLOPHON[lang][mode].format(a=e(auteur)) + (COMPOSE[lang] if compose and mode not in ("relu", "verifie", "duo") else "") + "."]
    # la dernière ligne dit déjà qu'aucun humain n'a tout relu : ne pas le répéter
    paras += [re.sub(r" ([:;?!»])", "\u00a0\\1", e(p.strip())).replace("« ", "«\u00a0") for p in re.split(r"\||(?<=\.) (?=Aucune? |No )", detail)
              if p.strip() and not re.search("relecture humaine|human review", p)]
    if mode in ("oui", "sous-agents", "verifie"):
        paras.append(NON_RELU[lang])
    return (f'<style>{STYLE_COLOPHON}</style><div class="ia-colophon"><svg viewBox="0 0 24 24" aria-hidden="true">{GRAVURES[mode]}</svg>'
            + "".join(f"<p>{p}</p>" for p in paras) + "</div>")


def metas(mode, auteur, titre="", url=""):
    """Balises du <head> : ai-disclosure (proposition du W3C) et, pour une page publiée, schema.org."""
    valeur, source = MODES[verifier(mode)]
    sortie = [f'<meta name="ai-disclosure" content="{valeur}">']
    if url and source:
        d = {"@context": "https://schema.org", "@type": "WebPage", "name": titre, "url": url, "creditText": auteur,
             "digitalSourceType": f"https://schema.org/{source}DigitalSource"}
        sortie.append('<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False).replace("<", "\\u003c") + "</script>")
    return sortie
