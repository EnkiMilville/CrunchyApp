"""Écrit docs/apercu_ambiances.md : des exemples par ambiance, pour juger les règles à l'œil.

Pour chaque ambiance : les 12 animes les plus populaires (qu'on connaît) et 8 au hasard.
À lancer après construire_catalogue.py.
"""

import json
import random
from collections import Counter
from pathlib import Path

from ambiances import AMBIANCES

RACINE = Path(__file__).resolve().parent.parent
CATALOGUE = RACINE / "site" / "catalogue.json"
SORTIE = RACINE / "docs" / "apercu_ambiances.md"


def main():
    animes = json.loads(CATALOGUE.read_text(encoding="utf-8"))["animes"]
    avec = [a for a in animes if a["ambiances"] or a["popularite"]]  # retrouvés dans AniList
    nb = Counter(len(a["ambiances"]) for a in avec)
    random.seed(2)
    l = ["# Aperçu des ambiances", "",
         f"{len(avec)} animes retrouvés dans AniList. Nombre d'ambiances par anime : "
         + ", ".join(f"{k} → {nb[k]}" for k in sorted(nb)), ""]
    for nom in AMBIANCES:
        liste = [a for a in avec if nom in a["ambiances"]]
        populaires = sorted(liste, key=lambda a: -a["popularite"])[:12]
        reste = [a for a in liste if a not in populaires]
        hasard = random.sample(reste, min(8, len(reste)))
        l += [f"## {nom} — {len(liste)} animes ({100 * len(liste) // len(avec)} %)", ""]
        for titre, groupe in (("Populaires", populaires), ("Au hasard", hasard)):
            l += [f"**{titre}** : " + " · ".join(
                f"{a['titre']} ({', '.join(x for x in a['ambiances'] if x != nom) or '—'})" for a in groupe), ""]
    sans = sorted((a for a in avec if not a["ambiances"]), key=lambda a: -a["popularite"])
    l += [f"## Sans ambiance — {len(sans)} animes", "", " · ".join(a["titre"] for a in sans[:20]), ""]
    SORTIE.write_text("\n".join(l), encoding="utf-8")
    print(f"Aperçu écrit : {SORTIE.relative_to(RACINE)}")


if __name__ == "__main__":
    main()
