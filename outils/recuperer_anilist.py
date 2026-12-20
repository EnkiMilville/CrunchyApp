"""Récupère depuis AniList tous les animes licenciés par Crunchyroll (tous pays confondus).

API GraphQL publique. Une entrée AniList = une saison (ou un film), d'où les
relations PREQUEL/SEQUEL gardées pour les regrouper. Résultat : donnees/brut/anilist.json
"""

import json
import time
from pathlib import Path

from reseau import ecrire_json, requete_json

RACINE = Path(__file__).resolve().parent.parent
SORTIE = RACINE / "donnees" / "brut" / "anilist.json"
API = "https://graphql.anilist.co"
ID_CRUNCHYROLL = 5  # identifiant de Crunchyroll parmi les sources de liens AniList
PAR_PAGE = 50
PAUSE = 2.1  # AniList limite à 30 requêtes par minute en ce moment

# Champs demandés pour chaque anime (repris par completer_anilist.py).
CHAMPS = """
      id
      title { romaji english native }
      synonyms
      format
      seasonYear
      averageScore
      popularity
      isAdult
      genres
      tags { name rank isGeneralSpoiler isMediaSpoiler }
      description(asHtml: false)
      coverImage { large }
      externalLinks { site url }
      relations { edges { relationType node { id type } } }
"""

REQUETE = """
query ($page: Int) {
  Page(page: $page, perPage: %d) {
    pageInfo { hasNextPage }
    media(type: ANIME, licensedById: %d, sort: ID) { %s }
  }
}
""" % (PAR_PAGE, ID_CRUNCHYROLL, CHAMPS)


def simplifier(media):
    """Ne garde que les champs utiles ; les relations sont réduites aux suites/préquelles."""
    return {
        "id": media["id"],
        "titres": [t for t in media["title"].values() if t] + media["synonyms"],
        "titre": media["title"]["english"] or media["title"]["romaji"],
        "format": media["format"],
        "annee": media["seasonYear"],
        "note": media["averageScore"],
        "popularite": media["popularity"],
        "adulte": media["isAdult"],
        "genres": media["genres"],
        # Tags qui dévoilent l'intrigue écartés : ils fausseraient l'ambiance perçue.
        "tags": {
            t["name"]: t["rank"]
            for t in media["tags"]
            if not (t["isGeneralSpoiler"] or t["isMediaSpoiler"])
        },
        "description": media["description"] or "",
        "affiche": media["coverImage"]["large"],
        "liens_crunchyroll": [
            l["url"] for l in media["externalLinks"] if l["site"] == "Crunchyroll"
        ],
        "suites": [
            e["node"]["id"]
            for e in media["relations"]["edges"]
            if e["relationType"] in ("PREQUEL", "SEQUEL") and e["node"]["type"] == "ANIME"
        ],
    }


def main():
    resultats, page = [], 1
    while True:
        corps = json.dumps({"query": REQUETE, "variables": {"page": page}}).encode()
        reponse = requete_json(API, corps, {"Content-Type": "application/json"})
        donnees = reponse["data"]["Page"]
        resultats += [simplifier(m) for m in donnees["media"]]
        print(f"  page {page} : {len(resultats)} entrées")
        if not donnees["pageInfo"]["hasNextPage"]:
            break
        page += 1
        time.sleep(PAUSE)
    ecrire_json(SORTIE, resultats)
    print(f"{len(resultats)} entrées écrites dans {SORTIE.relative_to(RACINE)}")


if __name__ == "__main__":
    main()
