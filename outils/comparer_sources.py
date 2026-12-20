"""Compare les catalogues Crunchyroll (France) et AniList, et écrit un rapport.

À lancer après recuperer_crunchyroll.py et recuperer_anilist.py.
Résultat : docs/rapport_comparaison.md
"""

import json
import random
import re
import unicodedata
from collections import Counter
from pathlib import Path

from ambiances import AMBIANCES, ambiances

RACINE = Path(__file__).resolve().parent.parent
BRUT = RACINE / "donnees" / "brut"
RAPPORT = RACINE / "docs" / "rapport_comparaison.md"


def lire(nom):
    return json.loads((BRUT / nom).read_text(encoding="utf-8"))


def normaliser(titre):
    """Titre réduit à ses lettres et chiffres, sans accents ni mention « (VOSTA) »."""
    titre = re.sub(r"\((vosta|vf|vostfr)\)", "", titre.lower())
    titre = unicodedata.normalize("NFKD", titre).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", titre)


def cles_lien(url):
    """Identifiant et slug Crunchyroll tirés d'un lien AniList.

    Liens récents : crunchyroll.com/series/GEXH3W29Z/slug ; anciens : crunchyroll.com/slug.
    """
    chemin = re.sub(r"^https?://(www\.)?crunchyroll\.com", "", url).split("?")[0]
    morceaux = [m for m in chemin.split("/") if m and not re.fullmatch(r"[a-z]{2}(-[a-z]{2})?", m)]
    identifiant = None
    if len(morceaux) >= 2 and morceaux[0] in ("series", "watch"):
        identifiant = morceaux[1]
        morceaux = morceaux[2:]
    slug = morceaux[-1].lower() if morceaux else None
    return identifiant, slug


def groupes_anilist(entrees):
    """Regroupe les saisons d'une même œuvre (relations suite/préquelle) : id -> n° de groupe."""
    parent = {e["id"]: e["id"] for e in entrees}

    def racine(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for e in entrees:
        for s in e["suites"]:
            if s in parent:
                parent[racine(s)] = racine(e["id"])
    return {i: racine(i) for i in parent}


def lire_complement():
    """Correspondances trouvées par recherche (completer_anilist.py), vide si pas encore lancé."""
    chemin = BRUT / "anilist_complement.json"
    return json.loads(chemin.read_text(encoding="utf-8")) if chemin.exists() else {}


def rapprocher(crunchy, anilist, complement=None):
    """Associe à chaque série Crunchyroll les entrées AniList correspondantes.

    Par lien d'abord (identifiant, puis slug), puis par titre, enfin par le complément
    {id Crunchyroll: entrée AniList} trouvé par recherche. Renvoie
    {id Crunchyroll: [entrées AniList]} et {id Crunchyroll: "lien" | "titre" | "recherche"}.
    """
    par_id = {c["id"]: c for c in crunchy}
    par_slug = {c["slug"]: c for c in crunchy if c["slug"]}
    par_titre = {normaliser(c["titre"]): c for c in crunchy}
    associations, methode = {}, {}

    for a in anilist:
        trouve, comment = None, None
        for url in a["liens_crunchyroll"]:
            identifiant, slug = cles_lien(url)
            trouve = par_id.get(identifiant) or par_slug.get(slug)
            if trouve:
                comment = "lien"
                break
        if not trouve:
            for titre in a["titres"]:
                trouve = par_titre.get(normaliser(titre))
                if trouve:
                    comment = "titre"
                    break
        if trouve:
            associations.setdefault(trouve["id"], []).append(a)
            # Une seule association par lien suffit à classer la série « par lien ».
            if methode.get(trouve["id"]) != "lien":
                methode[trouve["id"]] = comment
    for id_crunchyroll, entree in (complement or {}).items():
        if id_crunchyroll not in associations:
            associations[id_crunchyroll] = [entree]
            methode[id_crunchyroll] = "recherche"
    return associations, methode


def principale(entrees):
    """Entrée AniList de référence pour une série : la plus ancienne (souvent la saison 1)."""
    return min(entrees, key=lambda e: (e["annee"] or 9999, e["id"]))


def pourcent(n, total):
    return f"{n} ({100 * n / total:.0f} %)" if total else "0"


def main():
    crunchy, anilist = lire("crunchyroll.json"), lire("anilist.json")
    groupes = groupes_anilist(anilist)
    associations, methode = rapprocher(crunchy, anilist, lire_complement())
    avec_st_fr = [c for c in crunchy if "fr-FR" in c["sous_titres"]]
    l = []  # lignes du rapport

    l += ["# Comparaison Crunchyroll (France) / AniList", ""]
    l += ["## Crunchyroll", ""]
    l += [f"- Titres : {len(crunchy)} ({sum(c['type'] == 'serie' for c in crunchy)} séries, "
          f"{sum(c['type'] == 'film' for c in crunchy)} films)"]
    l += [f"- Avec sous-titres français : {pourcent(len(avec_st_fr), len(crunchy))}"]
    sans = [c for c in crunchy if "fr-FR" not in c["sous_titres"]]
    l += [f"- Sans sous-titres français : {len(sans)}, dont {sum(not c['sous_titres'] for c in sans)} "
          "sans aucune info de sous-titres"]
    l += [f"  - exemples : {', '.join(c['titre'] for c in sans[:15])}"]
    l += [f"- Marqués adultes : {sum(c['adulte'] for c in crunchy)}"]
    categories = Counter(k for c in crunchy for k in c["categories"])
    l += ["- Catégories : " + ", ".join(f"{k} {n}" for k, n in categories.most_common() if n >= 10), ""]

    l += ["## AniList (licences Crunchyroll, tous pays)", ""]
    l += [f"- Entrées (saisons, films…) : {len(anilist)}"]
    l += [f"- Œuvres après regroupement des saisons : {len(set(groupes.values()))}"]
    l += ["- Formats : " + ", ".join(f"{k} {n}" for k, n in Counter(a["format"] for a in anilist).most_common()), ""]

    l += ["## Rapprochement", ""]
    nb = len(associations)
    l += [f"- Titres Crunchyroll FR retrouvés dans AniList : {pourcent(nb, len(crunchy))}"]
    l += [f"  - par lien : {sum(m == 'lien' for m in methode.values())}, "
          f"par titre seul : {sum(m == 'titre' for m in methode.values())}, "
          f"par recherche : {sum(m == 'recherche' for m in methode.values())}"]
    non_trouves = [c for c in avec_st_fr if c["id"] not in associations]
    l += [f"- Avec sous-titres FR mais absents d'AniList : {len(non_trouves)}"]
    l += [f"  - exemples : {', '.join(c['titre'] for c in non_trouves[:30])}"]
    # Les entrées trouvées par recherche ne font pas partie des groupes : ignorées ici.
    groupes_fr = {groupes[a["id"]] for liste in associations.values() for a in liste if a["id"] in groupes}
    hors_fr = {}
    for a in anilist:
        g = groupes[a["id"]]
        if g not in groupes_fr and a["format"] in ("TV", "MOVIE", "ONA"):
            if g not in hors_fr or a["popularite"] > hors_fr[g]["popularite"]:
                hors_fr[g] = a
    l += [f"- Œuvres AniList introuvables dans Crunchyroll FR : {len(hors_fr)} "
          "(ce qu'AniList seul proposerait à tort, ou titres mal rapprochés)"]
    populaires = sorted(hors_fr.values(), key=lambda a: -a["popularite"])[:25]
    l += [f"  - les plus populaires : {', '.join(a['titre'] for a in populaires)}", ""]

    l += ["## Ambiances (titres Crunchyroll avec sous-titres FR et retrouvés dans AniList)", ""]
    utiles = [c for c in avec_st_fr if c["id"] in associations]
    calcul = {c["id"]: ambiances(principale(associations[c["id"]])["genres"],
                                 principale(associations[c["id"]])["tags"]) for c in utiles}
    for nom in AMBIANCES:
        l += [f"- {nom} : {pourcent(sum(nom in a for a in calcul.values()), len(utiles))}"]
    l += [f"- Aucune ambiance : {pourcent(sum(not a for a in calcul.values()), len(utiles))}"]
    l += [f"- Avec une note AniList : "
          f"{pourcent(sum(principale(associations[c['id']])['note'] is not None for c in utiles), len(utiles))}", ""]

    l += ["## Échantillon au hasard (pour juger à l'œil)", ""]
    l += ["| Titre | Catégories Crunchyroll | Genres AniList | Ambiances | Note |", "|---|---|---|---|---|"]
    random.seed(1)
    for c in random.sample(utiles, min(20, len(utiles))):
        p = principale(associations[c["id"]])
        l += [f"| {c['titre']} | {', '.join(c['categories'])} | {', '.join(p['genres'])} | "
              f"{', '.join(calcul[c['id']])} | {p['note'] or ''} |"]

    RAPPORT.write_text("\n".join(l) + "\n", encoding="utf-8")
    print(f"Rapport écrit : {RAPPORT.relative_to(RACINE)}")


if __name__ == "__main__":
    main()
