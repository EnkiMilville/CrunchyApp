# Quel anime ce soir ?

Propose un anime au hasard parmi le catalogue **Crunchyroll France** (avec sous-titres français),
selon des critères tous facultatifs : ambiance, genres, film ou série, note minimale.

- **Page** : `site/` (HTML + JS, installable sur téléphone, fonctionne hors ligne).
- **Catalogue** : `site/catalogue.json`, construit par les scripts de `outils/` à partir de
  Crunchyroll (liste, résumés) et d'[AniList](https://anilist.co) (genres, ambiance, note).
  Mis à jour depuis le PC (voir plus bas) ; GitHub Actions publie la page à chaque push.

Projet personnel, sans lien avec Crunchyroll.

## Lancer en local

```powershell
cd C:\Users\EnkiM\Desktop\CrunchyApp
.venv\Scripts\python -m http.server 8765 -d site
```
puis ouvrir http://127.0.0.1:8765.

## Mettre à jour le catalogue

Depuis le PC (en France : depuis les serveurs de GitHub, Crunchyroll donne le catalogue américain).
Environ 10 minutes ; le script commite et pousse le nouveau catalogue, et la page se republie.

```powershell
cd C:\Users\EnkiM\Desktop\CrunchyApp
powershell -ExecutionPolicy Bypass -File outils\mettre_a_jour.ps1
```

Détails et décisions : `docs/CADRAGE.md`.
