# Quel anime ce soir ?

Propose un anime au hasard parmi le catalogue **Crunchyroll France** (avec sous-titres français),
selon des critères tous facultatifs : ambiance, genres, film ou série, note minimale.

- **Page** : `site/` (HTML + JS, installable sur téléphone, fonctionne hors ligne).
- **Catalogue** : `site/catalogue.json`, construit par les scripts de `outils/` à partir de
  Crunchyroll (liste, résumés) et d'[AniList](https://anilist.co) (genres, ambiance, note).
  Mis à jour chaque semaine par GitHub Actions.

Projet personnel, sans lien avec Crunchyroll.

## Lancer en local

```powershell
cd C:\Users\EnkiM\Desktop\CrunchyApp
.venv\Scripts\python -m http.server 8765 -d site
```
puis ouvrir http://127.0.0.1:8765.

## Mettre à jour le catalogue à la main

```powershell
cd C:\Users\EnkiM\Desktop\CrunchyApp
$env:PYTHONIOENCODING = "utf-8"
.venv\Scripts\python outils\recuperer_crunchyroll.py
.venv\Scripts\python outils\recuperer_anilist.py
.venv\Scripts\python outils\completer_anilist.py
.venv\Scripts\python outils\construire_catalogue.py
```

Détails et décisions : `docs/CADRAGE.md`.
