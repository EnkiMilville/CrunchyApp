# CrunchyApp — cadrage (2026-12-20)

## But
Proposer **un anime au hasard** du catalogue Crunchyroll (France), parmi ceux qui respectent
des critères. Usage personnel, un seul utilisateur.

## Décisions
- **Tous les critères sont facultatifs.** Sans critère : un anime au hasard dans tout le catalogue.
- Genres : plusieurs à la fois, l'anime doit **tous** les avoir.
- Ambiance : 6 à 8 ambiances (détente, émouvant, sombre, drôle, épique, tension…),
  calculées à partir de tags (sans IA en v1).
- Format : série ou film (facultatif). Note minimale (facultative).
- **Pas de filtre sur le nombre de saisons ou d'épisodes** : ça doit rester une surprise.
- Ne pas proposer les animes **déjà vus / pas intéressé** (liste gardée sur l'appareil).
- Affichage : titre, affiche, description, note, genres, lien vers Crunchyroll, bouton « Un autre ».
- Description en anglais acceptée en v1 (AniList ne l'a qu'en anglais).
- Données : **fichier local rafraîchi à la demande** (pas d'appel en direct pendant l'utilisation).
- Technique : **page HTML + JS** + fichier de données. Sur téléphone : installée comme
  PWA (raccourci sur l'écran d'accueil, plein écran, fonctionne hors ligne). Android seulement.

## Sources de données : on compare les deux
| | AniList (API GraphQL publique) | Catalogue Crunchyroll (API non officielle) |
|---|---|---|
| Accès | libre, stable | jeton anonyme `cr_web`, pays = FR détecté tout seul |
| Dispo en France | non garantie (filtre `licensedById: 5` = Crunchyroll, monde entier) | exacte |
| Genres | oui | oui (`tenant_categories`) |
| Ambiance | **oui, ~430 tags** (Iyashikei, Tragedy…) | non |
| Note | oui (`averageScore`) | à vérifier |
| Description | anglais | **français** |
| VF | non | oui (`audio_locales`) |
| Unité | une entrée par saison → à regrouper | une entrée par série |
| Risques | — | contraire aux CGU, Cloudflare bloque certains appels, peut casser |

Mesures du 2026-12-20 : Crunchyroll FR = 1503 séries + 118 films ; AniList = 3494 entrées licenciées Crunchyroll
(saisons comprises).

Piste probable : **catalogue Crunchyroll pour la liste (dispo FR exacte, résumé FR) + AniList pour
l'ambiance et la note**, en rapprochant les titres.

## Résultats de la comparaison (2026-12-20, voir docs/rapport_comparaison.md)
- Crunchyroll FR : 1621 titres (1503 séries, 118 films), dont 1388 avec sous-titres français.
  Les autres sont en VOSTA (anglais seulement) → exclus. Les films sont renvoyés avec le type « series » :
  le type vient de la requête.
- AniList seul proposerait à tort ~770 œuvres absentes de Crunchyroll FR (FMA Brotherhood, Steins;Gate…)
  → **le catalogue Crunchyroll est indispensable**, AniList sert à l'enrichir.
- 90 % des titres Crunchyroll retrouvés dans AniList (surtout par lien, sinon par titre).
- Ambiances : premier jet dans outils/ambiances.py, à affiner.
- Mise à jour depuis le téléphone : Crunchyroll interdit les appels depuis une autre page web (pas de CORS),
  donc **option A** : une tâche GitHub Actions planifiée lance les scripts et publie catalogue.json sur
  GitHub Pages (dépôt public, compte github.com/EnkiMilville). Secours : lancer les scripts sur le PC.

## Organisation (v1, 2026-12-20)
- `outils/recuperer_crunchyroll.py`, `outils/recuperer_anilist.py` → `donnees/brut/` (non versionné).
- `outils/construire_catalogue.py` → `site/catalogue.json` : titres Crunchyroll avec sous-titres FR, hors
  non-animes (live action, cérémonies, émissions, concerts) ; genres FR, ambiances, note AniList /100.
  Les titres absents d'AniList (~90) sont gardés, sans ambiance ni note.
- `outils/ambiances.py` : une règle par ambiance ; `outils/apercu_ambiances.py` → `docs/apercu_ambiances.md`
  pour juger les règles. `outils/comparer_sources.py` → `docs/rapport_comparaison.md`.
- `site/` : la page (index.html, style.css, app.js). Listes « À voir plus tard » et « Écartés » (déjà vu /
  pas intéressé) dans le localStorage ; leurs animes ne sont plus tirés. « Un autre » fait le tour des
  candidats sans répétition (remis à zéro quand un critère change).
  Genres et ambiances choisis : l'anime doit tous les avoir.
- Les résumés Crunchyroll finissent souvent par « ... » : c'est leur texte d'origine, pas une coupure.

## Ambiances validées (2026-12-20)
- Comédies romantiques légères (Horimiya, Nagatoro) : gardées dans « Détente ».
- « Drôle » : laissé large (genre Comédie ou tags d'humour), pas de version plus stricte.
- Pas d'ambiance « Romantique » : le genre Romance suffit.
- Films : nom de la série ajouté devant le titre quand Crunchyroll l'omet (slug de la série, sinon titre AniList).
- Pas d'export / import des listes : tout se fera sur le téléphone.
- Titres Crunchyroll absents de la liste AniList « licenciés Crunchyroll » (ex. Made in Abyss, rattaché
  à HIDIVE) : `outils/completer_anilist.py` les cherche par nom (puis par slug) et n'accepte que les
  correspondances sûres → `donnees/brut/anilist_complement.json`. 31 animes du catalogue restent sans AniList.
- **Ordre de mise à jour** : recuperer_crunchyroll → recuperer_anilist → completer_anilist → construire_catalogue
  (puis, pour juger : comparer_sources, apercu_ambiances).

## Version téléphone (PWA)
- `site/manifest.json` + `site/icones/` (dé + bouton lecture, générées par capture Chrome d'un SVG)
  + `site/sw.js` : réseau d'abord, cache si hors ligne (page et catalogue). Affiches non mises en cache.
- **Depuis GitHub (IP américaine), Crunchyroll renvoie le catalogue US** (2128 titres, 1312 avec sous-titres FR,
  dont des animes non disponibles en France) ; forcer le pays = contourner le géoblocage, exclu.
  → **Option A retenue** : le catalogue se met à jour depuis le PC avec `outils/mettre_a_jour.ps1`
  (4 scripts, puis commit + push de site/catalogue.json si changé). `.github/workflows/publier-site.yml`
  ne fait que publier `site/` sur GitHub Pages à chaque push (ou à la main).
- Plus tard si besoin (option B) : le PC comme machine d'exécution GitHub (« self-hosted runner »), pour
  lancer la mise à jour depuis le téléphone, PC allumé.
- Page : https://enkimilville.github.io/CrunchyApp/ — dépôt : https://github.com/EnkiMilville/CrunchyApp
