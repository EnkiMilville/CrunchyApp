"""Cherche dans AniList les titres Crunchyroll que recuperer_anilist.py n'a pas ramenés.

Cause : sur AniList, certains animes ne sont pas rattachés à Crunchyroll (ex. Made in Abyss,
lié à HIDIVE et Netflix), donc absents de la liste « licenciés par Crunchyroll ».
Pour chaque titre Crunchyroll FR sans correspondance, on lance une recherche par nom et on
n'accepte le résultat que s'il ressemble vraiment (titre, année, film ou série).

À lancer après recuperer_crunchyroll.py et recuperer_anilist.py.
Résultat : donnees/brut/anilist_complement.json ({id Crunchyroll: entrée AniList}).
"""

import json
import re
import time
from pathlib import Path

from comparer_sources import lire, normaliser, rapprocher
from construire_catalogue import est_un_anime
from recuperer_anilist import API, CHAMPS, PAUSE, simplifier
from reseau import ecrire_json, requete_json

RACINE = Path(__file__).resolve().parent.parent
SORTIE = RACINE / "donnees" / "brut" / "anilist_complement.json"

REQUETE = """
query ($recherche: String) {
  Page(perPage: 5) { media(search: $recherche, type: ANIME) { %s } }
}
""" % CHAMPS


def nettoyer(titre):
    """Titre Crunchyroll sans les mentions qui gênent la recherche."""
    return re.sub(r"\((vosta|vf|sub|série)\)", "", titre, flags=re.IGNORECASE).strip()


# Formats AniList acceptés pour un film ou une série Crunchyroll (pas de clips musicaux).
FORMATS = {
    "film": {"MOVIE", "OVA", "SPECIAL"},
    "serie": {"TV", "TV_SHORT", "ONA", "OVA", "SPECIAL"},
}


def ressemble(texte, c, a):
    """Vrai si l'entrée AniList `a` correspond bien au titre Crunchyroll `c`, cherché sous `texte`.

    Titre identique : accepté quelle que soit l'année (Crunchyroll donne parfois l'année
    d'ajout au catalogue : Sword Art Online « 2021 »). Titre seulement contenu dans l'autre
    (sous-titre en plus ou en moins) : il faut aussi la même année, à un an près.
    """
    if a["format"] not in FORMATS[c["type"]]:
        return False
    cherche = normaliser(texte)
    titres = [normaliser(t) for t in a["titres"]]
    if cherche in titres:
        return True
    annee_ok = c["annee"] and a["annee"] and abs(c["annee"] - a["annee"]) <= 1
    proche = any(len(cherche) >= 6 and len(t) >= 6 and (cherche in t or t in cherche) for t in titres)
    return bool(proche and annee_ok)


def chercher(texte):
    """Les 5 premiers résultats AniList pour `texte`."""
    corps = json.dumps({"query": REQUETE, "variables": {"recherche": texte}}).encode()
    reponse = requete_json(API, corps, {"Content-Type": "application/json"})
    time.sleep(PAUSE)
    return [simplifier(m) for m in reponse["data"]["Page"]["media"]]


def main():
    crunchy, anilist = lire("crunchyroll.json"), lire("anilist.json")
    associations, _ = rapprocher(crunchy, anilist)
    manquants = [c for c in crunchy
                 if "fr-FR" in c["sous_titres"] and est_un_anime(c) and c["id"] not in associations]
    print(f"{len(manquants)} titres à chercher")

    complement, refuses = {}, []
    for c in manquants:
        # Par le titre d'abord, puis par le slug (anglais, souvent avec le nom de la série :
        # « Vie ardente » -> kabaneri-of-the-iron-fortress-life-that-burns).
        essais = [nettoyer(c["titre"]), c["slug"].replace("-", " ").strip()]
        bon, premier = None, "rien"
        for texte in dict.fromkeys(t for t in essais if t):  # sans doublon, dans l'ordre
            resultats = chercher(texte)
            if resultats and premier == "rien":
                premier = f"{resultats[0]['titre']} ({resultats[0]['annee']})"
            # Parmi les candidats acceptables, l'année la plus proche : départage un remake et
            # l'original (Captain Tsubasa 2018 / 1983).
            acceptables = [a for a in resultats if ressemble(texte, c, a)]
            bon = min(acceptables, key=lambda a: abs((a["annee"] or 0) - (c["annee"] or 0)), default=None)
            if bon:
                break
        if bon:
            complement[c["id"]] = bon
            print(f"  OK   {c['titre']} ({c['annee']}) -> {bon['titre']} ({bon['annee']}, {bon['format']})")
        else:
            refuses.append(c["titre"])
            print(f"  NON  {c['titre']} ({c['annee']}) ; premier résultat : {premier}")

    ecrire_json(SORTIE, complement)
    print(f"{len(complement)} retrouvés, {len(refuses)} non retrouvés -> {SORTIE.relative_to(RACINE)}")


if __name__ == "__main__":
    main()
