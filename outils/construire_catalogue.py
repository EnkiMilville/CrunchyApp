"""Fusionne Crunchyroll (la liste, disponible en France) et AniList (ambiance, note).

À lancer après recuperer_crunchyroll.py et recuperer_anilist.py.
Résultat : site/catalogue.json, lu par la page.
"""

import json
import re
from datetime import date
from pathlib import Path

from ambiances import ambiances
from comparer_sources import lire, lire_complement, normaliser, principale, rapprocher
from reseau import ecrire_json

RACINE = Path(__file__).resolve().parent.parent
SORTIE = RACINE / "site" / "catalogue.json"

# Genres AniList et catégories Crunchyroll -> nom affiché. Les autres sont ignorés.
GENRES = {
    "Action": "Action", "Adventure": "Aventure", "Comedy": "Comédie", "Drama": "Drame",
    "Ecchi": "Ecchi", "Fantasy": "Fantasy", "Horror": "Horreur", "Mahou Shoujo": "Magical girl",
    "Mecha": "Mecha", "Music": "Musique", "Mystery": "Mystère", "Psychological": "Psychologique",
    "Romance": "Romance", "Sci-Fi": "Science-fiction", "Slice of Life": "Tranche de vie",
    "Sports": "Sport", "Supernatural": "Surnaturel", "Thriller": "Thriller",
    "Shonen": "Shōnen", "Shounen": "Shōnen", "Seinen": "Seinen",
    "Shojo": "Shōjo", "Shoujo": "Shōjo", "Josei": "Josei",
}

# Ce qui n'est pas un anime : prises de vues réelles, cérémonies, émissions, concerts…
CATEGORIES_EXCLUES = {"Reviews", "Culture", "J-Music"}
TITRES_EXCLUS = re.compile(
    r"live.action|\(drama\)|awards|crunchyroll presents|crunchyroll x|featured videos|"
    r"podcast|bones 25|interview|documentaire|1st live",
    re.IGNORECASE,
)


def est_un_anime(c):
    return not (set(c["categories"]) & CATEGORIES_EXCLUES or TITRES_EXCLUS.search(c["titre"]))


def nettoyer_description(texte):
    """Retire le HTML et la mention « (Source: …) » des résumés AniList."""
    texte = re.sub(r"<br\s*/?>", "\n", texte)
    texte = re.sub(r"<[^>]+>", "", texte)
    texte = re.sub(r"\(Source:[^)]*\)", "", texte)
    return re.sub(r"\n{3,}", "\n\n", texte).strip()


MOTS_VIDES = {"the", "a", "an", "le", "la", "les", "l", "un", "une", "de", "du", "des"}


def mots(texte):
    return [normaliser(m) for m in re.split(r"[\s\-:,!?.–]+", texte) if normaliser(m)]


def deja_nomme(titre, nom, slug):
    """Vrai si le titre cite déjà la série, même dans une autre langue.

    Test simple : le premier mot significatif du titre figure dans le nom ou le slug de la série
    (« Spy Family Code White » / SPY x FAMILY, « Yuru Camp – Le film » / Yuru Camp – Au grand air).
    """
    if normaliser(nom) in normaliser(titre):  # « Odd Taxi In The Woods » / ODDTAXI
        return True
    significatifs = [m for m in mots(titre) if m not in MOTS_VIDES and len(m) >= 3]
    return bool(significatifs) and significatifs[0] in set(mots(nom)) | set(mots(slug))


def titre_complet(c, p, series):
    """Titre d'un film avec le nom de sa série quand Crunchyroll l'omet.

    1. Le slug du film commence souvent par celui de sa série : « Vie ardente » a pour slug
       kabaneri-of-the-iron-fortress-life-that-burns -> « Kabaneri of the Iron Fortress – Vie ardente ».
       `series` : liste (slug, titre) des séries du catalogue.
    2. Sinon, si le titre AniList contient le titre Crunchyroll en plus long, on prend celui
       d'AniList : « Reminiscence Arc » -> « The Irregular at Magic High School: Reminiscence Arc ».
    """
    titre = c["titre"]
    if c["type"] != "film":
        return titre
    # Série au slug le plus long qui préfixe celui du film (au moins 6 caractères, pour éviter
    # les faux amis), sauf si son nom figure déjà dans le titre.
    possibles = [(slug, nom) for slug, nom in series
                 if len(slug) >= 6 and c["slug"].startswith(slug + "-")]
    if possibles:
        slug, nom = max(possibles, key=lambda s: len(s[0]))
        nom = re.sub(r"\s*\((série|vosta|sub|vf)\)", "", nom, flags=re.IGNORECASE)
        if deja_nomme(titre, nom, slug):
            return titre
        return f"{nom} – {titre}"
    if p:
        court, long_ = normaliser(titre), normaliser(p["titre"])
        if court and court in long_ and len(long_) > len(court):
            return p["titre"]
    return titre


def fiche(c, entrees_anilist, series):
    """Fiche d'un anime pour la page. `entrees_anilist` peut être vide."""
    p = principale(entrees_anilist) if entrees_anilist else None
    genres = {GENRES[g] for g in c["categories"] if g in GENRES}
    if p:
        genres |= {GENRES[g] for g in p["genres"] if g in GENRES}
    description = c["description"] or (nettoyer_description(p["description"]) if p else "")
    return {
        "titre": titre_complet(c, p, series),
        "description": description,
        "type": c["type"],
        "genres": sorted(genres),
        "ambiances": ambiances(p["genres"], p["tags"]) if p else [],
        "note": p["note"] if p else None,  # sur 100
        "popularite": p["popularite"] if p else 0,
        "annee": c["annee"],
        "affiche": c["affiche"],
        "lien": c["lien"],
    }


def main():
    crunchy, anilist = lire("crunchyroll.json"), lire("anilist.json")
    associations, _ = rapprocher(crunchy, anilist, lire_complement())
    gardes = [c for c in crunchy if "fr-FR" in c["sous_titres"] and est_un_anime(c)]
    series = [(c["slug"], c["titre"]) for c in crunchy if c["type"] == "serie" and c["slug"]]
    animes = [fiche(c, associations.get(c["id"], []), series) for c in gardes]
    animes.sort(key=lambda a: a["titre"].lower())
    ecrire_json(SORTIE, {"mise_a_jour": date.today().isoformat(), "animes": animes})
    print(f"{len(animes)} animes écrits dans {SORTIE.relative_to(RACINE)} "
          f"({len(crunchy) - len(gardes)} écartés : pas de sous-titres FR ou pas un anime)")


if __name__ == "__main__":
    main()
