"""Récupère le catalogue Crunchyroll (France) : séries et films.

API non officielle, celle qu'utilise le site : un jeton anonyme suffit et le pays
est déduit de l'adresse IP. Résultat : donnees/brut/crunchyroll.json
"""

import base64
import time
from pathlib import Path

from reseau import ecrire_json, requete_json

RACINE = Path(__file__).resolve().parent.parent
SORTIE = RACINE / "donnees" / "brut" / "crunchyroll.json"
API = "https://www.crunchyroll.com"
PAR_PAGE = 100


def jeton_anonyme():
    """Jeton du client web anonyme (`cr_web`), valable quelques minutes."""
    identifiants = base64.b64encode(b"cr_web:").decode()
    reponse = requete_json(
        f"{API}/auth/v1/token",
        donnees=b"grant_type=client_id",
        entetes={
            "Authorization": f"Basic {identifiants}",
            "Content-Type": "application/x-www-form-urlencoded",
        },
    )
    return reponse["access_token"]


def affiche(images, largeur=480):
    """Choisit l'affiche verticale la plus proche de `largeur` pixels."""
    tailles = (images.get("poster_tall") or [[]])[0]
    if not tailles:
        return None
    return min(tailles, key=lambda t: abs(t["width"] - largeur))["source"]


def simplifier(element, type_):
    """Ne garde que les champs utiles d'une série ou d'un film.

    `type_` est celui de la requête (« series » ou « movie_listing ») : le champ « type »
    de l'élément vaut « series » même pour les films.
    """
    meta = element.get("series_metadata") or element.get("movie_listing_metadata") or {}
    return {
        "id": element["id"],
        "titre": element["title"],
        "description": element.get("description") or "",
        "type": "serie" if type_ == "series" else "film",
        "slug": element.get("slug_title") or "",
        "categories": meta.get("tenant_categories") or [],
        "annee": meta.get("series_launch_year") or meta.get("movie_release_year"),
        "sous_titres": meta.get("subtitle_locales") or [],
        "audio": meta.get("audio_locales") or [],
        "adulte": meta.get("is_mature", False),
        "affiche": affiche(element.get("images") or {}),
        "lien": f"https://www.crunchyroll.com/fr/series/{element['id']}/{element.get('slug_title', '')}",
    }


def recuperer_type(jeton, type_):
    """Parcourt tout le catalogue d'un type, page par page (ordre alphabétique, stable)."""
    resultats, debut = [], 0
    while True:
        page = requete_json(
            f"{API}/content/v2/discover/browse?type={type_}&n={PAR_PAGE}&start={debut}"
            "&sort_by=alphabetical&locale=fr-FR",
            entetes={"Authorization": f"Bearer {jeton}"},
        )
        resultats += page["data"]
        debut += PAR_PAGE
        print(f"  {type_} : {len(resultats)} / {page['total']}")
        if debut >= page["total"] or not page["data"]:
            return resultats
        time.sleep(1)  # rester discret


def main():
    jeton = jeton_anonyme()
    catalogue = {}  # par identifiant : un film déjà vu comme série devient « film »
    for type_ in ("series", "movie_listing"):
        for element in recuperer_type(jeton, type_):
            catalogue[element["id"]] = simplifier(element, type_)
    catalogue = list(catalogue.values())
    ecrire_json(SORTIE, catalogue)
    print(f"{len(catalogue)} titres écrits dans {SORTIE.relative_to(RACINE)}")


if __name__ == "__main__":
    main()
