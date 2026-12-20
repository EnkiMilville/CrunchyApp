"""Petits outils réseau communs aux scripts de récupération (bibliothèque standard seulement)."""

import json
import time
import urllib.error
import urllib.request

# Sans User-Agent de navigateur, AniList et Crunchyroll répondent 403 (protection anti-robots).
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)


def requete_json(url, donnees=None, entetes=None, essais=5):
    """Envoie une requête (POST si `donnees`, sinon GET) et renvoie la réponse JSON.

    En cas de 429 (trop de requêtes) ou d'erreur serveur, attend puis réessaie.
    """
    entetes = {"User-Agent": USER_AGENT, "Accept": "application/json", **(entetes or {})}
    for essai in range(essais):
        requete = urllib.request.Request(url, donnees, entetes)
        try:
            with urllib.request.urlopen(requete, timeout=30) as reponse:
                return json.load(reponse)
        except urllib.error.HTTPError as erreur:
            if erreur.code == 429 or erreur.code >= 500:
                attente = int(erreur.headers.get("Retry-After") or 10 * (essai + 1))
                print(f"  {erreur.code} reçu, nouvel essai dans {attente} s")
                time.sleep(attente)
                continue
            raise
    raise RuntimeError(f"Abandon après {essais} essais : {url}")


def ecrire_json(chemin, objet):
    """Écrit `objet` en JSON lisible (UTF-8, accents conservés)."""
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(json.dumps(objet, ensure_ascii=False, indent=1), encoding="utf-8")
