#!/usr/bin/env python3
"""Vérification du skill : construit exemple.md et le cours d'exemple dans un dossier temporaire et exige des bilans
propres (« OK », aucune ligne « erreur : » ni « avis : »), avec une couverture et sa planche ; une page de chimie
(mhchem, molécules d'après leur SMILES) ; compose chaque motif dans
chaque place et chaque teinte, sur plusieurs tirages ; contrôle favicons et titres d'onglet (le même favicon sur tout le
cours, l'icône d'écran d'accueil d'une page publiée, les clés icone: et onglet:, les dessins sur mesure) ; si un
navigateur Chromium est là, ouvre chaque page à jouets sans interface et exige que leur code ait tourné sans erreur, et
fabrique l'image à partager de chaque figure, tableau et jouet, la même à la largeur d'un téléphone et fidèle aux animations ;
avec --pdf, produit aussi le PDF de exemple.md et celui d'une page à couverture.

    python3 tests/verifier.py [--pdf]

Code de sortie : 0 si tout est propre, 1 sinon.
"""
import argparse
import http.server
import re
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

ICI = Path(__file__).resolve().parent
RACINE = ICI.parent
sys.path.insert(0, str(RACINE))
import cassetin  # noqa: E402
import couverture  # noqa: E402
import graphique  # noqa: E402
import icone  # noqa: E402
import motifs  # noqa: E402

echecs = []

ENTIERE = """---
titre: Une couverture entière
court: Essai
soustitre: dessinée à la main
auteur: A. Auteur
date: 2026-11-19
description: Couverture entière dessinée, favicon dessiné, titre d'onglet choisi.
tirage: #765ba7
couverture: claire
onglet: Essai de couverture
url: https://exemple.org/essai.html
---

::: couverture
<svg viewBox="0 0 200 300">
<rect width="200" height="300" fill="var(--cf)"/>
<circle cx="100" cy="110" r="60" fill="var(--ca)"/>
<text x="16" y="250" font-size="24">{TITRE}</text>
<text x="16" y="270" font-size="9" font-weight="400">{auteur} · {annee}</text>
</svg>
:::

::: icone
<svg viewBox="0 0 32 32"><circle cx="16" cy="16" r="9" stroke="currentColor" stroke-width="3"/><circle cx="16" cy="16" r="3" fill="var(--ca)"/></svg>
:::

## Une section

Du texte.

## Une autre

Encore du texte.
"""


# Sujets, en français et en anglais : chacun doit désigner son motif (premier ex aequo admis) ; à droite de « ≠ »,
# un sujet d'un autre domaine qui ne doit pas tomber sur ce motif.
SUJETS = {
    # sciences du vivant, médecine, informatique, ingénierie, sciences humaines
    "Phylogénie des primates": "phylogenie", "Natural selection and speciation": "phylogenie",
    "Mitose et cycle cellulaire": "division", "Stem cells and cancer": "division",
    "Proies et prédateurs": "proies", "Ecosystems and food webs": "proies",
    "Neurosciences cognitives": "influx", "Synaptic plasticity": "influx",
    "Immunologie des vaccins": "clones", "Antibodies and antigens": "clones",
    "Épidémiologie des maladies infectieuses": "contagion", "Epidemic modelling": "contagion",
    "Dépistage et biomarqueurs": "depistage", "Clinical medicine": "depistage",
    "Imagerie médicale": "sinogramme", "Medical imaging: MRI and CT": "sinogramme",
    "Réseaux de neurones": "perceptron", "Artificial intelligence": "perceptron",
    "Apprentissage automatique": "grappes", "Machine learning": "grappes",
    "Cryptographie": "brassage", "Hash functions and encryption": "brassage",
    "Algorithmes de tri": "tri", "Data structures": "tri",
    "Électronique numérique": "pistes", "Printed circuit boards": "pistes",
    "Traitement du signal": "harmoniques", "Signal processing and filtering": "harmoniques",
    "Transition énergétique": "rubans", "Renewable energy": "rubans",
    "Robotique": "poses", "Robot kinematics": "poses",
    "Macroéconomie": "volatilite", "Economics of financial markets": "volatilite",
    "Sociologie urbaine": "schelling", "Residential segregation": "schelling",
    "Démographie": "pyramide", "Population ageing": "pyramide",
    "Histoire contemporaine": "frise", "Medieval history": "frise",
    "Dérive génétique et coalescence": "derive", "Population genetics": "derive",
    "Génomique comparée": "alignement", "Sequence alignment": "alignement",
    "Morphogenèse et motifs de Turing": "morphogenese", "Developmental biology": "morphogenese",
    "Rythmes circadiens": "circadien", "Biological clocks and jet lag": "circadien",
    "Repliement des protéines": "repliement", "Protein folding": "repliement",
    "Lois de Mendel": "mendel", "Mendelian inheritance": "mendel",
    "Recombinaison et crossing-over": "recombinaison", "Chromosome recombination": "recombinaison",
    "Pharmacologie": "dose", "Dose-response curves": "dose",
    "Analyse de survie": "survie", "Clinical trials": "survie",
    "Troubles du sommeil": "sommeil", "Sleep medicine": "sommeil",
    "Électrophorèse et PCR": "electrophorese", "Gel electrophoresis and PCR": "electrophorese",
    "Physiologie et homéostasie": "homeostasie", "Endocrinology": "homeostasie",
    "Les grands modèles de langage": "attention", "Large language models": "attention",
    "Arbres de décision": "decision", "Random forests": "decision",
    "Plus courts chemins": "dedale", "Shortest path algorithms": "dedale",
    "Traitement d'images": "quadrants", "Image compression": "quadrants",
    "IA générative": "debruitage", "Diffusion models": "debruitage",
    "Numération binaire": "binaire", "Computer architecture": "binaire",
    "Télécommunications numériques": "symboles", "Wireless communications": "symboles",
    "Génie civil": "isostatiques", "Structural engineering": "isostatiques",
    "Mix énergétique": "mix", "Electricity consumption": "mix",
    "Robotique mobile et SLAM": "lidar", "Autonomous vehicles": "lidar",
    "Reconnaissance vocale": "spectrogramme", "Speech processing": "spectrogramme",
    "Fabrication additive": "parcours", "3D printing": "parcours",
    "Analyse syntaxique": "syntaxe", "Dependency parsing": "syntaxe",
    "Migrations internationales": "migrations", "International trade": "migrations",
    "Inégalités de revenu": "fortunes", "Wealth inequality": "fortunes",
    "Élections législatives": "hemicycle", "Political science": "hemicycle",
    "Généalogie": "ascendance", "Family history": "ascendance",
    "Théorie des jeux": "nash", "Game theory": "nash",
}
HORS_SUJET = {
    # sciences du vivant, médecine, informatique, ingénierie, sciences humaines
    "Microscopie électronique à balayage": "pistes", "Vieillissement des polymères": "pyramide", "Volatilité relative": "volatilite",
    "Inégalités de Cauchy-Schwarz": "schelling", "Période d'un pendule": "frise", "Énergie libre de mélange": "rubans",
    "Électricité et magnétisme": "rubans", "Cinématique du point": "poses", "Loi de Fourier et conduction thermique": "harmoniques",
    "Harmonic oscillator": "harmoniques", "Diffraction des rayons X": "sinogramme", "Espèces endémiques": "contagion",
    "Essai de compression": "quadrants", "Diagrammes binaires liquide-vapeur": "binaire", "Ponts hydrogène": "isostatiques",
    "Mobilité des porteurs de charge": "migrations", "Attracteur de Lorenz": "fortunes", "Nuage de points et régression": "lidar",
    "Dosage acido-basique": "dose", "Laser beam focusing": "isostatiques", "Diffusion de la chaleur": "debruitage",
    # alimentation, nutrition, cuisine et pharmacologie
    "Régime permanent et régime transitoire": "adipeux", "Régime laminaire": "adipeux", "Alimentation électrique": "ration",
    "Conservation de l'énergie": "decimation", "Saturation d'un amplificateur": "insaturation", "Chronic pain": "alveoles",
    "Classification périodique": "decision", "Inflation cosmique": "volatilite", "Énergie libre de mélange": "mix",
}


def sujets():
    """Les mots du sujet désignent le bon motif, en français et en anglais, sans prendre ceux d'un autre domaine ;
    chaque motif a sa marque de favicon."""
    avant = len(echecs)
    for sujet, attendu in SUJETS.items():
        sc = couverture.proposer(sujet)
        if attendu not in [m for m, s in sc if s == sc[0][1]]:
            echecs.append(f"sujet « {sujet} » : {attendu} attendu, {', '.join(m for m, _ in sc[:3]) or 'aucun motif'}")
    for sujet, exclu in HORS_SUJET.items():
        sc = couverture.proposer(sujet)
        if exclu in [m for m, s in sc if s == sc[0][1]]:
            echecs.append(f"sujet « {sujet} » : {exclu} ne devrait pas venir")
    sans_marque = [m for m in motifs.MOTIFS if not icone.marque(m)]
    if sans_marque:
        echecs.append("motifs sans marque de favicon : " + ", ".join(sans_marque))
    print(f"  {len(SUJETS)} sujets, {len(HORS_SUJET)} hors sujet, marques des motifs : {'erreur' if len(echecs) > avant else 'ok'}")


def balise(page, motif):
    m = re.search(motif, page)
    return m.group(0) if m else ""


def motifs_et_glyphes():
    """Chaque motif dans chaque place et chaque teinte, sur quelques tirages ; chaque glyphe en SVG et en PNG."""
    d = couverture.mesurer("<p>Un texte de quelques mots pour mesurer.</p>", [], "Essai")
    meta = {"titre": "Essai de couverture", "auteur": "A. Auteur", "date": "2026", "soustitre": "un sous-titre"}
    for nom in motifs.MOTIFS:
        for k, (teinte, place) in enumerate((t, p) for t in ("claire", "encre", "sombre") for p in ("haut", "bas", "plein", "fond")):
            try:
                h = couverture.composer(meta, d, "fr", nom, teinte, place, "#0078bf", 1000 + 37 * k)
                if "<svg" not in h:
                    echecs.append(f"motif {nom} ({teinte}, {place}) : pas de dessin")
            except Exception as x:  # noqa: BLE001
                echecs.append(f"motif {nom} ({teinte}, {place}) : {x!r}")
    sans_mots = [m for m, liste in motifs.INDICES.items() if not liste]
    if sans_mots:
        echecs.append("motifs sans mots du sujet : " + ", ".join(sans_mots))
    pal = couverture.palette("#00a95c", "encre")
    for nom, prims in icone.GLYPHES.items():
        try:
            if not icone.png(prims, pal, 32).startswith(b"\x89PNG") or "<svg" not in icone.dessiner(nom, pal):
                echecs.append(f"glyphe {nom} : rendu vide")
        except Exception as x:  # noqa: BLE001
            echecs.append(f"glyphe {nom} : {x!r}")
    print(f"  {len(motifs.MOTIFS)} motifs × 4 places × 3 teintes, {len(icone.GLYPHES)} marques : "
          f"{'erreur' if any(x.startswith(('motif', 'glyphe')) for x in echecs) else 'ok'}")


# Le sujet d'un document (en français et en anglais) doit désigner son motif, seul en tête de --motifs ; un bloc par
# domaine.
CHOIX = {}
# sciences exactes : physique et astronomie, Terre et climat, mathématiques, chimie générale
CHOIX.update({
    "Interférences et diffraction de la lumière": "interference", "Wave optics and interference": "interference",
    "Relativité générale et trous noirs": "geodesiques", "General relativity and spacetime": "geodesiques",
    "Physique statistique : le modèle d'Ising": "ising", "Statistical mechanics of magnetism": "ising",
    "Formation des galaxies": "galaxie", "Stellar astrophysics": "galaxie",
    "Introduction à la cosmologie": "cosmique", "Dark matter and the cosmic web": "cosmique",
    "Géologie structurale : plis et failles": "plissement", "Sedimentary geology": "plissement",
    "Sismologie et ondes sismiques": "sismogramme", "Earthquake seismology": "sismogramme",
    "Océanographie physique": "gyres", "Ocean circulation and eddies": "gyres",
    "Météorologie dynamique": "isobares", "Weather forecasting": "isobares",
    "Le changement climatique": "rechauffement", "Climate change and global warming": "rechauffement",
    "Équations différentielles ordinaires": "isoclines", "Ordinary differential equations": "isoclines",
    "Systèmes dynamiques et chaos": "attracteur", "Chaos theory and strange attractors": "attracteur",
    "Algèbre : théorie des groupes": "modulo", "Modular arithmetic": "modulo",
    "Probabilités et variables aléatoires": "galton", "Probability theory": "galton",
    "Théorie des nœuds": "entrelacs", "Knot theory and braids": "entrelacs",
    "Théorie des nombres : les nombres premiers": "ulam", "Prime numbers": "ulam",
    "Spectroscopie infrarouge et RMN": "raies", "Infrared spectroscopy": "raies",
    "Électrochimie et corrosion": "electrode", "Batteries and electrochemistry": "electrode",
    "Chimie quantique : orbitales moléculaires": "orbitales", "Quantum chemistry": "orbitales",
    "Chimie analytique : chromatographie": "chromato", "Gas chromatography": "chromato",
})
# sciences exactes, suite
CHOIX.update({
    "Électrostatique et champ électrique": "dipole", "Electric fields and charges": "dipole",
    "Champ magnétique et aimants": "limaille", "Magnetic fields and solenoids": "limaille",
    "Mécanique céleste": "kepler", "Orbital mechanics": "kepler",
    "Oscillateurs harmoniques": "lissajous", "Harmonic oscillators and pendulums": "lissajous",
    "Modes propres et ondes stationnaires": "chladni", "Standing waves and normal modes": "chladni",
    "Physique des particules": "collision", "Particle physics at the LHC": "collision",
    "Physique du solide": "brillouin", "Solid state physics and band structure": "brillouin",
    "Physique des plasmas et fusion nucléaire": "chirikov", "Hamiltonian chaos and the standard map": "chirikov",
    "Évolution stellaire": "hertzsprung", "Stellar evolution and the main sequence": "hertzsprung",
    "Observer le ciel nocturne": "circumpolaire", "Astrophotography of the night sky": "circumpolaire",
    "Lentilles gravitationnelles": "lentille", "Strong and weak lensing": "lentille",
    "Paquets d'ondes et équation de Schrödinger": "paquets", "Wave packets and dispersion": "paquets",
    "Supraconductivité": "abrikosov", "Superconductors and quantum vortices": "abrikosov",
    "Cartographie et géomorphologie": "hachures", "Terrain and hillshade": "hachures",
    "Volcanologie": "orgues", "Basalt and columnar jointing": "orgues",
    "La banquise arctique": "banquise", "Sea ice and the cryosphere": "banquise",
    "Hydrologie des bassins versants": "affluents", "River networks and watersheds": "affluents",
    "Circulation atmosphérique et courant-jet": "rossby", "The jet stream and Rossby waves": "rossby",
    "Précipitations et orages": "averse", "Rainfall and monsoons": "averse",
    "Paléoclimat et carottes glaciaires": "carottes", "Ice cores and paleoclimate": "carottes",
    "Tectonique des plaques": "dorsale", "Plate tectonics and seafloor spreading": "dorsale",
    "Les dunes du désert": "dunes", "Aeolian sand transport": "dunes",
    "Physique des nuages": "nebulosite", "Cloud cover from satellite imagery": "nebulosite",
    "Hydrogéologie des milieux poreux": "poreux", "Groundwater and aquifers": "poreux",
    "Aléa sismique": "epicentres", "Seismicity and active faults": "epicentres",
    "L'ensemble de Mandelbrot": "mandelbrot", "Fractal geometry": "mandelbrot",
    "Courbes de Hilbert et de Peano": "hilbert", "Space-filling curves": "hilbert",
    "Pavages apériodiques": "penrose", "Penrose tilings and quasicrystals": "penrose",
    "La baderne d'Apollonius": "apollonius", "Circle packing": "apollonius",
    "Le nombre d'or": "angledor", "The golden ratio and Fibonacci": "angledor",
    "La conjecture de Syracuse": "collatz", "The Collatz conjecture": "collatz",
    "Théorie des graphes et coloration": "quatrecouleurs", "Graph coloring": "quatrecouleurs",
    "Séries de Fourier": "epicycles", "Fourier series and harmonic analysis": "epicycles",
    "Géométrie hyperbolique": "hyperbolique", "Non-Euclidean geometry": "hyperbolique",
    "Tableaux de Young": "young", "Integer partitions": "young",
    "Analyse complexe": "complexe", "Complex analysis": "complexe",
    "Courbes paramétrées": "spirographe", "Spirograph curves": "spirographe",
    "Algèbre linéaire": "tesseract", "The fourth dimension": "tesseract",
    "Cristallographie et diffraction des rayons X": "laue", "X-ray crystallography": "laue",
    "Le tableau périodique": "mendeleiev", "The periodic table of elements": "mendeleiev",
    "Réactions oscillantes": "belousov", "The Belousov-Zhabotinsky reaction": "belousov",
    "Anneaux de Liesegang": "liesegang", "Periodic precipitation": "liesegang",
    "Théorie cinétique des gaz": "maxwell", "Kinetic theory of gases": "maxwell",
    "Chimie des solutions": "solvatation", "Solvation and solubility": "solvatation",
    "Chiralité et stéréochimie": "miroir", "Chirality and enantiomers": "miroir",
    "Nucléation et croissance cristalline": "nucleation", "Crystal growth and nucleation": "nucleation",
    "Spectroscopie RMN": "multiplets", "NMR spectroscopy": "multiplets",
    "Agrégation des colloïdes": "agregat", "Colloid aggregation": "agregat",
    "Osmose et pression osmotique": "osmose", "Osmosis": "osmose",
    "Zéolithes et catalyse hétérogène": "zeolithe", "Zeolites and porous materials": "zeolithe",
})
# cours de M2 : polymères, génie de la réaction, optimisation et digitalisation, prévention des risques
CHOIX.update({
    "Réticulation et point de gel": "gel", "Gelation and thermoset networks": "gel",
    "Copolymères à blocs et statistiques": "copolymeres", "Block copolymers": "copolymeres",
    "Polymères ramifiés et greffés": "peignes", "Branched and grafted polymers": "peignes",
    "Vieillissement et dégradation des polymères": "coupures", "Polymer aging and degradation": "coupures",
    "Extrusion : peau de requin et gonflement en filière": "extrudats", "Extrusion instabilities and die swell": "extrudats",
    "Étirage et striction des thermoplastiques": "striction", "Cold drawing and necking": "striction",
    "Charges renforçantes : noir de carbone et silice": "agregats", "Carbon black and silica fillers": "agregats",
    "Craquelures et cavitation": "fibrilles", "Crazing and adhesion": "fibrilles",
    "Réactions consécutives et sélectivité": "selectivite", "Selectivity in multiple reactions": "selectivite",
    "Catalyse hétérogène et module de Thiele": "thiele", "Catalyst pellets and effectiveness factor": "thiele",
    "Réacteurs gaz-liquide et transfert de matière": "barbotage", "Bubble columns and gas-liquid mass transfer": "barbotage",
    "Écoulement laminaire et dispersion de Taylor": "poiseuille", "Laminar flow and velocity profile": "poiseuille",
    "La méthode du simplexe de Nelder-Mead": "simplexe", "Nelder-Mead simplex search": "simplexe",
    "Optimisation multi-objectif et front de Pareto": "compromis", "Multi-objective optimization": "compromis",
    "Logique booléenne et tables de vérité": "boole", "Boolean logic and truth tables": "boole",
    "Modulation de largeur d'impulsion sur Arduino": "mli", "PWM and duty cycle": "mli",
    "Le jumeau numérique d'un procédé": "jumeau", "Digital twin of a process": "jumeau",
    "Régression par les moindres carrés": "ecarts", "Least squares regression": "ecarts",
    "Couches de protection et LOPA": "tranches", "Layers of protection analysis": "tranches",
    "Zones ATEX et atmosphères explosives": "zonage", "Hazardous area classification": "zonage",
})
# arts, musique, jeux et sport
CHOIX.update({
    "Une discothèque de disques vinyles": "sillon", "Vinyl records and turntables": "sillon",
    "Rythmes euclidiens et polyrythmie": "euclide", "Drum patterns and polyrhythms": "euclide",
    "Harmonie et accords en musique": "tonnetz", "Music theory: chords and harmony": "tonnetz",
    "Stratégie au jeu de hex": "hex", "Connection games on a hexagonal board": "hex",
    "Apprendre les échecs sur Lichess": "attaques", "Chess tactics and puzzles": "attaques",
    "Répertoire d'ouvertures aux échecs": "ouvertures", "Monte Carlo tree search": "ouvertures",
    "Tissage et armures textiles": "armure", "Weaving on a loom": "armure",
    "Typographie et mise en page": "gris", "Typography and page layout": "gris",
    "Plan d'entraînement pour un marathon": "seances", "Interval training for runners": "seances",
    "Le FabLab et la découpe laser": "imbrication", "Laser cutting in a makerspace": "imbrication",
})
HORS_SUJET.update({"Disque de Poincaré": "sillon", "Rythmes biologiques": "euclide", "Tissus biologiques": "armure",
                   "Théorie des jeux": "hex", "Arbres de décision": "ouvertures"})

# psychologie, psychiatrie et cognition
CHOIX.update({
    "Mémoire et oubli": "oubli", "Spaced repetition and the forgetting curve": "oubli",
    "Le trouble de stress post-traumatique": "intrusions", "PTSD and intrusive memories": "intrusions",
    "Le trouble bipolaire": "humeur", "Major depression": "humeur",
    "Conditionnement opérant et habitudes": "renforcement", "Reinforcement schedules": "renforcement",
    "Addiction, rechute et rémission": "rechute", "Relapse prevention in addiction": "rechute",
    "Attention et perception visuelle": "saillance", "Visual search and salience": "saillance",
    "Troubles anxieux et thérapie d'exposition": "exposition", "Panic disorder and CBT": "exposition",
    "Troubles du comportement alimentaire": "restriction", "Anorexia nervosa": "restriction",
    "Psychologie du développement": "elagage", "Synaptic pruning in adolescence": "elagage",
    "Régulation émotionnelle et fenêtre de tolérance": "fenetre", "Emotion regulation": "fenetre",
})
HORS_SUJET.update({
    "Dépression atmosphérique et cyclones": "humeur", "Plasticité des métaux": "elagage", "Constante de dissociation d'un acide": "fenetre",
    "Rythmes circadiens et mélatonine": "humeur", "Troubles du sommeil": "fenetre", "Développement durable": "elagage",
})

# alimentation, nutrition, cuisine et pharmacologie
CHOIX.update({
    "Index glycémique et pics de glycémie": "glycemie", "Blood glucose after meals": "glycemie",
    "Guide de la rétatrutide": "accumulation", "Pharmacokinetics of weekly injections": "accumulation",
    "Classement des skyrs": "egouttage", "Yogurt and cheese making": "egouttage",
    "Acides gras saturés et insaturés": "insaturation", "Dietary fats and omega-3": "insaturation",
    "Le pain au levain": "alveoles", "Sourdough bread baking": "alveoles",
    "Mayonnaise et émulsions": "emulsion", "Milk homogenization": "emulsion",
    "Pasteurisation et conservation des aliments": "decimation", "Food safety and sterilization": "decimation",
    "Cuisson de la viande": "cuisson", "Cooking science": "cuisson",
    "Nutrition par euro": "ration", "Daily nutrient requirements": "ration",
    "Perte de poids et obésité": "adipeux", "Adipose tissue and weight loss": "adipeux",
})
# mots ambigus : un mot général pèse moins qu'un mot précis (« ~ »), une expression d'un autre sens ne compte pas (SAUF) ;
# en-têtes de pages du site
CHOIX.update({
    "Stress et anxiété": "exposition", "Skyrs : protéines et prix": "egouttage", "Insuline": "glycemie",
    "Le pain de mie": "alveoles", "Back pain and analgesics": "influx",
    "Rétatrutide : tout comprendre, de la molécule à l'injection": "accumulation", "Finir le projet 823 au FabLab": "imbrication",
})
HORS_SUJET.update({
    "Mémoire de master": "oubli", "Thérapie génique": "exposition", "Back pain": "alveoles", "Pain au levain": "influx",
    "Huile moteur": "insaturation", "Disque dur": "sillon", "Rythme cardiaque": "euclide", "Skyrs : protéines et prix": "helice",
    "Stress et anxiété": "traction", "Insuline": "homeostasie",
})


def choix_par_sujet():
    """Chaque sujet de CHOIX désigne son motif, seul en tête ; chaque motif a sa marque de favicon."""
    faux = []
    for sujet, attendu in CHOIX.items():
        p = couverture.proposer(sujet, 4)
        tete = [m for m, sc in p if p and sc == p[0][1]]
        if tete != [attendu]:
            faux.append(f"« {sujet} » → {', '.join(tete) or 'rien'} (attendu : {attendu})")
    echecs.extend("choix du motif : " + f for f in faux)
    sans_marque = [m for m in motifs.MOTIFS if m not in icone.MARQUE_DE]
    if sans_marque:
        echecs.append("motifs sans marque de favicon : " + ", ".join(sans_marque))
    print(f"  {len(CHOIX)} sujets → motif : {'erreur' if faux or sans_marque else 'ok'}")


def favicons(tmp):
    """Le même favicon sur tout le cours, titres d'onglet, clés icone: et onglet:, dessins sur mesure."""
    pages = {f.name: f.read_text(encoding="utf-8") for f in (tmp / "cours").glob("*.html")}
    icones = {n: balise(p, r'<link rel="icon" type="image/svg\+xml" href="[^"]+">') for n, p in pages.items()}
    if not all(icones.values()) or len(set(icones.values())) != 1:
        echecs.append("cours : favicon absent ou différent d'une page à l'autre")
    if "<title>Chapitre 1 · " not in pages.get("01-flory-huggins.html", ""):
        echecs.append("chapitre : titre d'onglet « Chapitre 1 · … — cours » absent")
    src = tmp / "essai.md"
    src.write_text(ENTIERE, encoding="utf-8")
    lancer([str(src), "-o", str(tmp / "essai.html"), "--icones"])
    page = (tmp / "essai.html").read_text(encoding="utf-8")
    for attendu, quoi in (('class="couverture couv-entiere', "couverture entière"), ("<title>Essai de couverture</title>", "onglet:"),
                          ('property="og:title" content="Essai de couverture"', "og:title"),
                          ('rel="apple-touch-icon" href="data:image/png;base64,', "apple-touch-icon"), ("ESSAI</text>", "{TITRE}")):
        if attendu not in page:
            echecs.append(f"page d'essai : {quoi} absent")
    if "A. Auteur · 2026" not in page:
        echecs.append("page d'essai : {auteur} · {annee} non remplacés")
    if 'class="icone"' in page or "%3Ccircle cx='16' cy='16' r='9'" not in page:
        echecs.append("page d'essai : favicon dessiné (::: icone) absent ou bloc resté dans la page")
    if not (tmp / "essai.icones.html").is_file():
        echecs.append("planche des favicons absente")
    for valeur, attendu in (("icone: lettre", "font-weight='700'"), ("icone: non", None), ("icone: https://exemple.org/i.png", 'href="https://exemple.org/i.png"')):
        f = tmp / "icone.md"
        f.write_text(f"---\ntitre: Essai\ndescription: Essai.\n{valeur}\n---\n\nTexte.\n", encoding="utf-8")
        lancer([str(f), "-o", str(tmp / "icone.html")])
        p = (tmp / "icone.html").read_text(encoding="utf-8")
        if attendu is None and 'rel="icon"' in p:
            echecs.append("icone: non : un favicon est posé")
        elif attendu and attendu not in p:
            echecs.append(f"{valeur} : favicon attendu absent")


CHIMIE = """---
titre: Chimie
auteur: A. Auteur
date: 2026-12-05
description: mhchem et molécules dessinées d'après leur SMILES.
tirage: #00838a
---

## Équations

La combustion : \\[\\ce{CH4 + 2 O2 -> CO2 + 2 H2O}\\qquad \\pu{-890 kJ mol-1}\\] et \\(\\ce{H2O <=> H+ + OH-}\\).

## Molécules

::: molecule Styrène, d'après son SMILES. {#fig-styrene smiles="C=Cc1ccccc1"}
:::

La [](#fig-styrene) ; le chlorure de vinyle dans la ligne : `C=CCl`{.smiles}.

::: molecule Aspirine, ester surligné. {#fig-aspirine smiles="CC(=O)Oc1ccccc1C(=O)O" surligne="C(=O)Oc"}
:::

::: reaction Estérification, atomes suivis. {#fig-ester smiles="[CH3:1][C:2](=[O:3])[OH:4].[OH:5][CH2:6][CH3:7]>>[CH3:1][C:2](=[O:3])[O:5][CH2:6][CH3:7].[OH2:4]"}
:::

::: reaction Diels-Alder, écrite avec un produit de trop. {#fig-da smiles="C=CC=C.C=C>>C1=CCCCC1.O"}
:::
"""


def chimie(tmp):
    """mhchem (\\ce, \\pu) et molécules et réactions : figure numérotée, dessin dans la ligne, surlignage, formules
    brutes et bilan atomique au bilan, SMILES faux et motif absent refusés."""
    src = tmp / "chimie.md"
    src.write_text(CHIMIE, encoding="utf-8")
    sortie = lancer([str(src), "-o", str(tmp / "chimie.html")])
    page = (tmp / "chimie.html").read_text(encoding="utf-8") if (tmp / "chimie.html").is_file() else ""
    if "molécules : fig-styrene C8H8 ; C=CCl C2H3Cl ; fig-aspirine C9H8O4" not in sortie:
        echecs.append("chimie : formules brutes absentes ou fausses dans le bilan")
    if "fig-ester C2H4O2 + C2H6O → C4H8O2 + H2O (équilibrée)" not in sortie or \
            "fig-da C4H6 + C2H4 → C6H10 + H2O (non équilibrée : H 10 → 12, O 0 → 1)" not in sortie:
        echecs.append("chimie : bilan atomique des réactions absent ou faux")
    if page.count('class="mol-sur" fill="var(--tirage)"') != 2 or 'class="mol-sur" fill="var(--bleu)"' not in page or \
            '<figure id="fig-ester" class="molecule reaction">' not in page:
        echecs.append("chimie : surlignage de l'aspirine ou couleurs suivies de la réaction en défaut")
    if not re.search(r'<figure id="fig-styrene" class="molecule"><svg width="[\d.]+em" role="img"', page):
        echecs.append("chimie : figure de la molécule absente")
    if 'class="molecule-ligne"' not in page or "figure 1" not in page or 'class="katex-erreur"' in page:
        echecs.append("chimie : molécule dans la ligne, renvoi ou formule mhchem en défaut")
    faux = tmp / "faux.md"
    faux.write_text(CHIMIE.replace('smiles="C=Cc1ccccc1"', 'smiles="C1CC("'), encoding="utf-8")
    r = subprocess.run([sys.executable, str(RACINE / "cassetin.py"), str(faux), "-o", str(tmp / "faux.html")],
                       capture_output=True, text=True)
    if "SMILES refusé" not in r.stdout:
        echecs.append("chimie : un SMILES faux passe sans erreur")
    faux.write_text(CHIMIE.replace('surligne="C(=O)Oc"', 'surligne="N"'), encoding="utf-8")
    r = subprocess.run([sys.executable, str(RACINE / "cassetin.py"), str(faux), "-o", str(tmp / "faux.html")],
                       capture_output=True, text=True)
    if "motif à surligner absent" not in r.stdout:
        echecs.append("chimie : un motif à surligner absent de la molécule passe sans erreur")
    print(f"  chimie : {'ok' if not any(e.startswith('chimie') for e in echecs) else 'erreur'}")


BIBLIO_MD = """---
titre: Une page à bibliographie
auteur: A. Auteur
date: 2026-12-14
description: Citations liées à leur référence et liste des références écrite par le gabarit.
biblio: refs.json
---

## Une section

Un fait [Hay 2026, p. 3 ; Institut 2019]{.src} et un second [Hay 2026]{.src}.

## Références {-}

::: bibliographie
:::
"""
BIBLIO_JSON = """{
 "Hay 2026": {"author": [{"family": "Hay", "given": "Phillipa"}, {"family": "Touyz", "given": "Stephen"}], "title": "Bulimia nervosa",
              "container-title": "Nature Reviews Disease Primers", "issued": {"date-parts": [[2026]]}, "volume": "12", "page": "49",
              "DOI": "10.1038/s41572-026-00726-6", "groupe": "Synthèses", "marque": "lu en entier"},
 "Institut 2019": {"author": [{"literal": "Un institut"}], "title": "Une recommandation", "issued": {"date-parts": [[2019]]},
                   "URL": "https://exemple.org/reco", "groupe": "Recommandations", "note": "Une note."}
}"""


def bibliographie(tmp):
    """biblio: refs.json : citations liées à leur entrée (avec précision de page), liste groupée, renvois en retour ;
    une clé inconnue donne un avis."""
    import biblio
    (tmp / "refs.json").write_text(BIBLIO_JSON, encoding="utf-8")
    src = tmp / "biblio.md"
    src.write_text(BIBLIO_MD, encoding="utf-8")
    lancer([str(src), "-o", str(tmp / "biblio.html")])
    page = (tmp / "biblio.html").read_text(encoding="utf-8") if (tmp / "biblio.html").is_file() else ""
    if page.count('class="cite"') != 3 or 'href="#ref-hay-2026"' not in page or 'id="cit-hay-2026-2"' not in page:
        echecs.append("bibliographie : citations non liées à leur entrée")
    if ('<li id="ref-hay-2026">' not in page or "Hay P, Touyz S. Bulimia nervosa. <i>Nature Reviews Disease Primers</i>" not in page
            or "doi:10.1038/s41572-026-00726-6" not in page or 'class="bib-groupe">Recommandations' not in page
            or 'class="bib-marque">lu en entier' not in page or 'href="#cit-hay-2026-1"' not in page):
        echecs.append("bibliographie : liste des références incomplète")
    if '<details class="bibliographie"><summary>' not in page:
        echecs.append("bibliographie : la liste n'est pas repliée dans un volet")
    if 'class="src-colle"' not in page:
        echecs.append("bibliographie : la ponctuation qui suit une citation n'est pas retenue sur sa ligne")
    refs = biblio.charger(tmp / "refs.json")
    vus = []
    biblio.citer('<span class="src">Inconnu 2020</span>', refs, "fr", vus)
    if not vus or "Inconnu 2020" not in vus[0]:
        echecs.append("bibliographie : une clé absente du fichier passe sans avis")
    if biblio.cle_auto({"author": [{"family": "Keel"}, {"family": "Klump"}], "issued": {"date-parts": [[2003]]}}) != "Keel et Klump 2003":
        echecs.append("bibliographie : clé automatique fausse")


FOND_MD = """---
titre: Une page à fond animé
auteur: A. Auteur
date: 2026-12-14
description: Un dessin au trait derrière le titre.
---

::: fond
<svg viewBox="0 0 200 200"><g class="tourne" style="--duree:80s"><circle cx="100" cy="100" r="60" fill="none" stroke="currentColor" stroke-dasharray="300 77"/></g></svg>
:::

## Une section

Du texte.
"""


def fond_anime(tmp):
    """Bloc « ::: fond » : le SVG quitte le corps et passe derrière le titre, avec ses styles d'animation."""
    src = tmp / "fond.md"
    src.write_text(FOND_MD, encoding="utf-8")
    lancer([str(src), "-o", str(tmp / "fond.html")])
    page = (tmp / "fond.html").read_text(encoding="utf-8") if (tmp / "fond.html").is_file() else ""
    if '<header class="titre">\n<div class="fond" aria-hidden="true"><svg' not in page or '<main' not in page or 'class="fond"' in page.split("<main", 1)[1]:
        echecs.append("fond animé : le dessin n'est pas posé derrière le titre, hors du corps")
    if "fond-tourne" not in page or "prefers-reduced-motion" not in page:
        echecs.append("fond animé : styles d'animation absents de la page")


DECENTRE_MD = """---
titre: Une figure décentrée
auteur: A. Auteur
date: 2026-12-16
description: Un dessin qui n'occupe que la gauche de son viewBox.
---

<figure id="fig-gauche"><svg viewBox="0 0 400 100" role="img" aria-label="Un rectangle à gauche"><rect x="10" y="10" width="200" height="80" fill="currentColor"/></svg><figcaption>Un rectangle à gauche.</figcaption></figure>
"""


GRAPHIQUE_MD = """---
titre: Graphiques
auteur: A. Auteur
date: 2026-12-17
description: Un tableau devient un graphique.
tirage: #f15060
---

## Essai

Voir la [](#fig-b).

::: graphique {unite="%" repere="1 : témoin"}
| Cas | F | H |
|---|--:|--:|
| Un | 1 234,5 | −20 |
| L'autre & co | × 5,86 | n. d. |

: Des *barres*. {#fig-b}
:::

::: graphique {type="courbes"}
| Année | A | B |
|---|--:|--:|
| 2015 | 1 | 2 |
| 2016 | 2 |  |
| 2017 | 3 | 4 |

: Des courbes. {#fig-c}
:::
"""


def graphiques(tmp):
    """Bloc « ::: graphique » : figure numérotée, chiffres lus, séries loin de l'encre de la page ; fautes signalées."""
    src = tmp / "graphique.md"
    src.write_text(GRAPHIQUE_MD, encoding="utf-8")
    lancer([str(src), "-o", str(tmp / "graphique.html")])
    page = (tmp / "graphique.html").read_text(encoding="utf-8") if (tmp / "graphique.html").is_file() else ""
    if page.count('class="graphique"><svg') + page.count('class="graphique">\n<svg') != 2 or '<figure id="fig-b"' not in page or "figure 1</a>" not in page:
        echecs.append("graphique : figures absentes ou non numérotées")
    if 'fill="var(--orange)"' in page or 'fill="var(--bleu)"' not in page:
        echecs.append("graphique : seconde série trop proche de l'encre de la page")
    for t, lang, v in (("1 234,5", "fr", 1234.5), ("−20", "fr", -20), ("× 5,86", "fr", 5.86), ("1,234.5", "en", 1234.5), ("1,4 %", "fr", 1.4), ("n. d.", "fr", None)):
        if graphique.lire(t, lang) != (v, False):
            echecs.append(f"graphique : « {t} » lu {graphique.lire(t, lang)}")
    for avant, apres, dit in (("× 5,86", "abc", "n'est pas un nombre"), ("× 5,86", "10–20", "plusieurs nombres"), ('unite="%"', 'couleurs="rose vert"', "couleur inconnue"),
                              ('type="courbes"', 'type="camembert"', "inconnu : barres"), ('repere="1 : témoin"', 'repere="témoin"', "illisible")):
        faux = tmp / "graphique-faux.md"
        faux.write_text(GRAPHIQUE_MD.replace(avant, apres), encoding="utf-8")
        r = subprocess.run([sys.executable, str(RACINE / "cassetin.py"), str(faux), "-o", str(tmp / "graphique-faux.html")], capture_output=True, text=True)
        if dit not in r.stdout:
            echecs.append(f"graphique : « {apres} » passe sans être signalé")


def decentre(tmp):
    """Sans aucune option, un dessin qui n'occupe que la gauche de son viewBox donne un avis « dessin décentré »."""
    src = tmp / "decentre.md"
    src.write_text(DECENTRE_MD, encoding="utf-8")
    r = subprocess.run([sys.executable, str(RACINE / "cassetin.py"), str(src), "-o", str(tmp / "decentre.html")],
                       capture_output=True, text=True)
    if "dessin décentré dans son SVG (Figure 1)" not in r.stdout:
        echecs.append("mesure des figures : un dessin décentré passe sans avis")


ETIQUETTES_MD = """---
titre: Des étiquettes
description: Essai.
---

## Schéma

<figure id="fig-etiq"><svg viewBox="0 0 300 120" role="img" aria-label="Essai.">
<path d="M10 30H290" stroke="currentColor" fill="none"/>
<path d="M10 90H290" stroke="currentColor" fill="none"/>
<text x="150" y="34" text-anchor="middle" font-size="13">barrée</text>
<rect x="110" y="75" width="80" height="30" fill="var(--papier)" stroke="currentColor"/>
<text x="150" y="94" text-anchor="middle" font-size="13">posée</text>
</svg><figcaption>Essai.</figcaption></figure>
"""


def etiquettes(tmp):
    """Un trait qui barre une étiquette donne un avis ; caché par la forme pleine où le texte est posé, il n'en donne pas."""
    src = tmp / "etiquettes.md"
    src.write_text(ETIQUETTES_MD, encoding="utf-8")
    r = subprocess.run([sys.executable, str(RACINE / "cassetin.py"), str(src), "-o", str(tmp / "etiquettes.html")],
                       capture_output=True, text=True)
    if "traversée par un trait (Figure 1) : « barrée »" not in r.stdout:
        echecs.append("mesure des figures : une étiquette barrée passe sans avis")
    if "posée" in r.stdout:
        echecs.append("mesure des figures : avis à tort pour une étiquette posée sur une forme pleine")


def couleurs_code():
    """Chaque couleur du code coloré se lit sur le fond du bloc, en clair et en sombre : contraste de 4,5 au moins (WCAG AA)."""
    css = (RACINE / "assets" / "cassetin.css").read_text(encoding="utf-8")

    def luminance(c):
        r, v, b = ((x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for x in (int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)))
        return .2126 * r + .7152 * v + .0722 * b

    def contraste(a, b):
        x, y = sorted((luminance(a), luminance(b)), reverse=True)
        return (x + .05) / (y + .05)
    paire = r"light-dark\((#[0-9a-f]{6}), (#[0-9a-f]{6})\)"
    fonds = re.search(r"--code-fond: " + paire, css).groups()
    regles = re.findall(r"^(code \.[^{]*?) \{ color: #[0-9a-f]{6}; color: " + paire, css, re.M)
    if len(regles) < 12:
        echecs.append(f"couleurs du code : {len(regles)} règles trouvées, 12 attendues")
    for nom, *teintes in regles:
        for theme, teinte, fond in zip(("clair", "sombre"), teintes, fonds):
            if contraste(teinte, fond) < 4.5:
                echecs.append(f"couleurs du code : {nom} en {theme}, contraste de {contraste(teinte, fond):.2f}")


def verifier_lecture(tmp, navigateur):
    """Extrait d'une source, étiquettes mal placées d'un schéma (signalées), numéro d'équation et légende sur téléphone."""
    src = tmp / "lecture.md"
    src.write_text("""---
titre: Essai
description: Essai.
---

## Un {#un}

::: res Nappe {#res-n}
\\[ a + b + c + d + e + f + g + h + i + j + k + l + m + n + o + p + q \\tag{1} \\]
:::

| Une colonne longue | Une autre colonne longue | Encore une colonne longue | Et une dernière colonne |
|---|---|---|---|
| anticonstitutionnellement | anticonstitutionnellement | anticonstitutionnellement | anticonstitutionnellement |

: Une légende assez longue pour dépasser la largeur d'un téléphone si elle suivait le tableau. {#tab-l}

## Deux

::: source {de="lecture.md#res-n"}
:::

<figure id="fig-e"><svg viewBox="0 0 200 100" role="img" aria-label="Essai"><path d="M0 50H200" stroke="currentColor"/><text x="60" y="54">barrée</text><text x="180" y="20">coupée au bord</text></svg><figcaption>Essai.</figcaption></figure>
""", encoding="utf-8")
    r = subprocess.run([sys.executable, str(RACINE / "cassetin.py"), str(src), "--apercu"], capture_output=True, text=True).stdout
    page = (tmp / "lecture.html").read_text(encoding="utf-8")
    if page.count("Nappe") < 2 or "res-n}" not in re.sub(r"<[^>]+>", "", page):
        echecs.append("lecture : extrait de source absent")
    if navigateur:
        for quoi in ("traversée par un trait", "coupée par le bord"):
            if quoi not in r:
                echecs.append(f"lecture : étiquette {quoi} non signalée")


def verifier_heritage(tmp):
    """Un chapitre reçoit du cours sa bibliographie et son adresse ; l'accueil qui ne cite rien ne donne pas d'avis."""
    d = tmp / "heritage"
    d.mkdir()
    (d / "refs.json").write_text('{"Essai 2026": {"title": "Un essai", "issued": {"date-parts": [[2026]]}}}', encoding="utf-8")
    (d / "index.md").write_text("---\ntitre: Essai\ncours: Essai\nauteur: A\ndescription: E.\nurl: https://exemple.fr/essai\nbiblio: refs.json\n---\n\n::: chapitres\n:::\n", encoding="utf-8")
    (d / "01-un.md").write_text("---\ntitre: Un : deux\nchapitre: 1\ndescription: E.\n---\n\n## T {#t}\n\nTexte [Essai 2026]{.src}.\n\n::: bibliographie\n:::\n", encoding="utf-8")
    lancer([str(d)])
    page = (d / "01-un.html").read_text(encoding="utf-8")
    for morceau, nom in (('href="https://exemple.fr/essai/01-un"', "adresse du chapitre"), ('id="ref-essai-2026"', "bibliographie du cours"), ("Un\u202f: deux</h1>", "espace fine du titre")):
        if morceau not in page:
            echecs.append(f"cours : {nom} absente")


def verifier_nouveautes(tmp):
    """Surtitre absent par défaut, sous-sections repliées sans emboîtement, cadre, chiffres, tampon, tableau triable."""
    src = tmp / "nouveautes.md"
    src.write_text("""---
titre: Essai
description: Essai.
---

## Méthode {#m}

::: chiffres
- **3,48 €** par jour
:::

| A | B |
|---|--:|
| [OUI]{.tampon .oui} | 2 |

: Essai. {#tab-t .triable}

### Premier {#un .repli .ouvert}

Texte, voir [](#deux).

### Second {#deux .repli}

Texte.
""", encoding="utf-8")
    lancer([str(src), "-o", str(tmp / "nouveautes.html")])
    page = (tmp / "nouveautes.html").read_text(encoding="utf-8")
    corps = page[page.index("<main"):]
    for quoi, vrai in (("surtitre par défaut", 'class="surtitre"' not in page),
                       ("deux replis l'un après l'autre", re.search(r'<details class="section" open>.*?</details>\s*<details class="section">', corps, re.S)),
                       ("renvoi vers un repli", "§\u202f1.2" in corps or "§ 1.2" in corps or "§\u00a01.2" in corps or "§&nbsp;1.2" in corps),
                       ("feuille des nouveaux blocs", all(x in page for x in (".chiffres", ".tampon.oui", "button.tri")))):
        if not vrai:
            echecs.append(f"nouveautés : {quoi}")


def lancer(args):
    r = subprocess.run([sys.executable, str(RACINE / "cassetin.py"), *args], capture_output=True, text=True)
    sortie = r.stdout + r.stderr
    print(sortie.rstrip())
    for ligne in sortie.splitlines():
        if ligne.startswith("cassetin : téléchargement de "):   # machine neuve : RDKit.js arrive, ce n'est pas un échec
            continue
        if ligne.startswith(("ERREURS ", "cassetin :")) or ligne.strip().startswith(("erreur :", "avis :")):
            echecs.append(ligne.strip())
    if r.returncode not in (0,):
        echecs.append(f"code de sortie {r.returncode} pour {' '.join(args)}")
    return sortie


def jouets(page, nav, tmp):
    """Ouvre la page sans interface et lit les drapeaux posés par la boîte à outils."""
    r = subprocess.run([nav, "--headless", "--disable-gpu", "--no-first-run", f"--user-data-dir={tmp / ('profil-' + page.stem)}",
                        "--virtual-time-budget=8000", "--dump-dom", page.resolve().as_uri()], capture_output=True, text=True, timeout=180)
    racine = re.search(r"<html[^>]*>", r.stdout)
    attributs = racine.group(0) if racine else ""
    if 'data-cours-pret="1"' not in attributs:
        echecs.append(f"{page.name} : la boîte à outils n'a pas démarré")
    m = re.search(r'data-cours-erreurs="(\d+)"', attributs)
    if m:
        echecs.append(f"{page.name} : {m.group(1)} erreur(s) dans le code des jouets")
    print(f"  jouets de {page.name} : {'erreur' if m or 'data-cours-pret' not in attributs else 'ok'}")


def images(page, nav, tmp):
    """Images à partager dans une fenêtre d'ordinateur puis dans une fenêtre étroite : toutes faites, et aux mêmes tailles."""
    pc, tel = (images_a(page, nav, tmp, l) for l in (1400, 500))
    if pc and tel and pc != tel:
        echecs.append(f"{page.name} : images à partager différentes sur écran étroit : {pc} et {tel}")


def dans_page(page, nav, tmp, largeur, script):
    """Ouvre la page et y exécute un script (async), dont la réponse (une chaîne) part à un serveur local : --dump-dom
    rendrait la main avant la fin du travail. Rend None sans réponse."""
    recu, fini = [], threading.Event()

    class Ecoute(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(204)
            self.end_headers()
            if self.path.startswith("/images?"):
                recu.append(self.path.split("?", 1)[1])
                fini.set()

        def log_message(self, *_):
            pass

    serveur = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Ecoute)
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    essai = tmp / f"images-{page.stem}.html"
    source = re.sub(r'<meta http-equiv="Content-Security-Policy"[^>]*>', "", page.read_text(encoding="utf-8"), count=1)
    avant, _, apres = source.rpartition("</body>")   # le dernier : le script de la page en contient un dans une chaîne
    essai.write_text(avant + """<script>addEventListener("load", async () => {
  let rep; try { rep = await (async () => { SCRIPT })(); } catch (e) { rep = "erreur " + e; }
  new Image().src = "http://127.0.0.1:PORT/images?" + rep;
});</script></body>""".replace("PORT", str(serveur.server_port)).replace("SCRIPT", script) + apres, encoding="utf-8")
    p = subprocess.Popen([nav, "--headless", "--disable-gpu", "--no-first-run", "--remote-debugging-port=0", f"--window-size={largeur},900",
                          f"--user-data-dir={tmp / f'profil-images-{page.stem}-{largeur}'}", essai.resolve().as_uri()],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    fini.wait(60)
    p.terminate()
    try:
        p.wait(15)
    except subprocess.TimeoutExpired:
        p.kill()
    serveur.shutdown()
    return recu[0] if recu else None


def images_a(page, nav, tmp, largeur):
    """Fabrique l'image à partager de chaque figure, tableau et jouet de la page : un PNG assez grand pour tous."""
    rep = dans_page(page, nav, tmp, largeur, """
  const blocs = [...document.querySelectorAll(".a-image")]; let bons = 0; const tailles = [];
  for (const b of blocs) { try { const i = await createImageBitmap(await cassetin.image(b)); tailles.push(i.width + 'x' + i.height); if (i.width > 800 && i.height > 100) bons++; } catch (e) { console.error(e); } }
  return bons + "/" + blocs.length + "/" + tailles;""")
    recu = [rep] if rep and rep.count("/") == 2 else []
    bons, total, tailles = (recu[0].split("/") if recu else ("", "0", ""))
    if not recu or bons != total or total == "0":
        echecs.append(f"{page.name} : images à partager {recu[0] if recu else 'sans réponse'}")
    print(f"  images à partager de {page.name}, fenêtre de {largeur} px : {bons + '/' + total if recu else 'erreur'}")
    return tailles


ANIME_MD = """---
titre: Essai des animations
plan: ligne
description: Page d'essai.
---

## Figures animées {#figures court="Figures"}

<figure id="fig-smil" data-image="8s"><svg viewBox="0 0 600 200" width="600" role="img" aria-label="Rectangle vert"><rect width="600" height="200" fill="#00ff00" opacity="0"><animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0;0.3;0.4;0.9;1" dur="10s" repeatCount="indefinite"/></rect></svg><figcaption>Boucle SVG.</figcaption></figure>

<figure id="fig-depl"><svg viewBox="0 0 600 200" width="600" role="img" aria-label="Rectangle vert"><rect width="600" height="200" fill="#00ff00"><animateMotion path="M0 0H600" dur="10s" repeatCount="indefinite"/></rect></svg><figcaption>Déplacement, gelé à mi-course.</figcaption></figure>

<figure id="fig-css"><svg viewBox="0 0 600 200" width="600" role="img" aria-label="Rectangle vert"><rect class="essai-css" width="600" height="200" fill="#00ff00"/></svg><figcaption>Boucle CSS, gelée.</figcaption></figure>

<figure id="fig-fin"><svg viewBox="0 0 600 200" width="600" role="img" aria-label="Rectangle vert"><rect class="essai-fin" width="600" height="200" fill="#00ff00"/></svg><figcaption>Animation jouée une fois.</figcaption></figure>

<figure id="fig-fixe"><svg viewBox="0 0 600 200" width="600" role="img" aria-label="Rectangle vert"><rect width="600" height="200" fill="#00ff00"/></svg><figcaption>Sans animation.</figcaption></figure>

<style>
.essai-css { opacity: 0; animation: essai 10s -5s linear infinite; }
@keyframes essai { 0%, 40% { opacity: 0; } 45%, 100% { opacity: 1; } }
.essai-fin { opacity: 0; animation: essai-fin 60s linear forwards; }
@keyframes essai-fin { to { opacity: 1; } }
</style>
"""


def animations(nav, tmp):
    """Bouton pause sur les seules figures en boucle ; image à partager fidèle : instant choisi, gelé, ou état final."""
    src = tmp / "anime.md"
    src.write_text(ANIME_MD, encoding="utf-8")
    lancer([str(src), "-o", str(tmp / "anime.html")])
    if '<nav class="sommaire-ligne"' not in (page := (tmp / "anime.html").read_text(encoding="utf-8")) or 'href="#figures">Figures</a>' not in page or 'id="plan"' in page:
        echecs.append("plan: ligne : sommaire sous le titre absent, ou panneau latéral en trop")
    rep = dans_page(tmp / "anime.html", nav, tmp, 1400, """
  for (let k = 0; k < 3; k++) await new Promise(requestAnimationFrame);   // l'horloge des SVG part à la première image
  const f = n => document.getElementById("fig-" + n), vert = async n => {
    const i = await createImageBitmap(await cassetin.image(f(n))), c = new OffscreenCanvas(i.width, i.height), g = c.getContext("2d");
    g.drawImage(i, 0, 0); const d = g.getImageData(0, Math.round(i.height * .3), i.width, 1).data; let v = 0;
    for (let k = 0; k < d.length; k += 4) if (d[k] < 40 && d[k + 1] > 200 && d[k + 2] < 40) v++;
    return Math.round(10 * v / i.width); };
  const boutons = ["smil", "depl", "css", "fin", "fixe"].map(n => f(n).querySelector(".pause") ? 1 : 0).join("");
  const s = f("depl").querySelector("svg"); f("depl").querySelector(".pause").click(); s.setCurrentTime(5);
  f("css").querySelector(".pause").click();
  const t = s.getCurrentTime(), r = [await vert("smil"), await vert("depl"), await vert("css"), await vert("fin"), await vert("fixe")];
  const gele = s.animationsPaused() && s.getCurrentTime() === t; f("depl").querySelector(".pause").click();
  return boutons + "/" + r.join(",") + "/" + (gele && !s.animationsPaused());""")
    boutons, verts, gele = (rep or "//").split("/") if (rep or "//").count("/") == 2 else (rep, "", "")
    v = [int(x) for x in verts.split(",")] if verts else [0] * 5
    ok = boutons == "11100" and gele == "true" and v[4] >= 8 and v[0] == v[2] == v[3] == v[4] and 3 <= v[1] <= 6
    if not ok:
        echecs.append(f"animations : bouton pause ou image à partager ({rep})")
    print(f"  animations, pause et image : {'ok' if ok else 'erreur'} ({rep})")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--pdf", action="store_true", help="produire aussi le PDF de exemple.md")
    o = p.parse_args()
    with tempfile.TemporaryDirectory(prefix="cassetin-test-", ignore_cleanup_errors=True) as tmp:
        tmp = Path(tmp)
        lancer([str(RACINE / "exemple.md"), "-o", str(tmp / "exemple.html")] + (["--pdf"] if o.pdf else []))
        if o.pdf and not (tmp / "exemple.pdf").is_file():
            echecs.append("exemple.pdf absent")
        lancer([str(RACINE / "exemples" / "cours"), "-o", str(tmp / "cours")])
        verifier_heritage(tmp)
        verifier_lecture(tmp, cassetin.navigateur())
        chimie(tmp)
        bibliographie(tmp)
        fond_anime(tmp)
        graphiques(tmp)
        motifs_et_glyphes()
        choix_par_sujet()
        sujets()
        favicons(tmp)
        verifier_nouveautes(tmp)
        couleurs_code()
        # couverture sur un chapitre (encre et densité héritées de l'accueil) et planche de tous les motifs
        chap = RACINE / "exemples" / "cours" / "01-flory-huggins.md"
        lancer([str(chap), "-o", str(tmp / "couv" / "chapitre.html"), "--couverture", "oui", "--planche"] + (["--pdf"] if o.pdf else []))
        if o.pdf and not (tmp / "couv" / "chapitre.pdf").is_file():
            echecs.append("PDF de la page à couverture absent")
        planche = (tmp / "couv" / "chapitre.couvertures.html").read_text(encoding="utf-8") if (tmp / "couv" / "chapitre.couvertures.html").is_file() else ""
        n_cases = planche.count('class="couv-case"')
        if n_cases < len(motifs.MOTIFS):
            echecs.append(f"planche : {n_cases} couvertures pour {len(motifs.MOTIFS)} motifs")
        if 'class="couverture ' not in (tmp / "couv" / "chapitre.html").read_text(encoding="utf-8"):
            echecs.append("couverture absente de la page")
        if not (tmp / "couv" / "chapitre.couvertures.html").is_file():
            echecs.append("planche des couvertures absente")
        nav = cassetin.navigateur()
        if nav:
            for page in sorted((tmp / "cours").glob("*.html")):
                if 'class="jouet' in page.read_text(encoding="utf-8"):
                    jouets(page, nav, tmp)
                    images(page, nav, tmp)
            images(tmp / "exemple.html", nav, tmp)
            animations(nav, tmp)
            decentre(tmp)
            etiquettes(tmp)
        else:
            print("  (pas de navigateur Chromium : jouets non exécutés)")
            if o.pdf:
                echecs.append("--pdf demandé, mais aucun navigateur trouvé")
    if echecs:
        print("\nÉCHEC :")
        for x in echecs:
            print("  " + x)
        return 1
    print("\nTout est propre.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
