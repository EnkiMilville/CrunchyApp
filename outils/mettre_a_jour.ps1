# Met à jour le catalogue depuis le PC (adresse IP française = catalogue Crunchyroll France),
# puis le commite et le pousse : GitHub republie alors la page toute seule.
# Lancement :
#   cd C:\Users\EnkiM\Desktop\CrunchyApp
#   powershell -ExecutionPolicy Bypass -File outils\mettre_a_jour.ps1

$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)   # racine du projet
$env:PYTHONIOENCODING = "utf-8"
$python = ".venv\Scripts\python.exe"

# Les quatre étapes, dans l'ordre (environ 10 minutes en tout).
foreach ($script in "recuperer_crunchyroll", "recuperer_anilist", "completer_anilist", "construire_catalogue") {
    Write-Host "`n=== $script ===" -ForegroundColor Cyan
    & $python -u "outils\$script.py"
    if ($LASTEXITCODE -ne 0) { throw "Échec de $script : catalogue publié inchangé." }
}

# Rapports pour juger le résultat (non bloquants).
& $python "outils\comparer_sources.py"
& $python "outils\apercu_ambiances.py"

# Rien de changé : rien à publier.
git diff --quiet -- site/catalogue.json
if ($LASTEXITCODE -eq 0) {
    Write-Host "`nCatalogue identique : rien à publier." -ForegroundColor Green
    exit 0
}

$date = Get-Date -Format "yyyy-MM-dd"
git add site/catalogue.json docs/rapport_comparaison.md docs/apercu_ambiances.md
git commit -m "Catalogue mis à jour le $date"
git push
if ($LASTEXITCODE -ne 0) { throw "Échec du push." }
Write-Host "`nCatalogue publié : la page sera à jour dans une minute environ." -ForegroundColor Green
