# Bibliographie

À lire dès qu'une page cite plus d'une dizaine d'articles (en dessous, `[Thermo 2026, p. 12]{.src}` suffit).

1. `biblio: refs.json` dans l'en-tête.
2. Remplir le fichier par DOI : `python3 <skill>/biblio.py refs.json ajouter 10.1038/… --cle "Hay 2026"` (`--groupe`, `--note`,
   `--marque` ; `verifier` : entrées incomplètes).
3. Dans le texte, les clés du fichier : `[Hay 2026 ; Bulik 2022, p. 4]{.src}`. Une clé absente du fichier donne un avis.
4. `::: bibliographie` puis `:::` là où écrire la liste (`{citees="oui"}` : seulement les sources citées sur la page, utile dans un cours) : repliée dans un volet qu'un clic sur une citation ouvre et que
   l'impression déplie ; `::: bibliographie {ouverte="oui"}` la laisse ouverte.

Chaque citation devient un lien (référence complète au survol), chaque entrée renvoie aux passages qui la citent.
