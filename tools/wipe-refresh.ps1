# wipe-refresh.ps1 - monthly force-wipe data refresh for Rust Companion, as one command.
# Plain ASCII only. Run after Rust's first-Thursday force wipe (next: ~Aug 6 2026).
#
# Pipeline (each step guarded - the script stops with a clear message on failure):
#   1. Download the rusthelp item-list page      -> scratch\itemlist.html
#   2. Download the SzyMig item JSON             -> scratch\szymig.json
#   3. Download the rusthelp techtree page       -> scratch\tt.html
#   4. python build_items.py     (data\items.json + scratch\image_ids.txt)
#   5. download_images.ps1       (fetch any NEW item icons; existing are skipped)
#   6. python build_techtree.py  (data\tech.json; also fetch icons it found missing)
#   7. download_craftpages.ps1   (one page per item slug, ~1000 pages, resumable)
#   8. python build_recipes.py   (data\recipes.json via tools\extract_recipe.py)
#   9. python build_wiki.py      (data\wiki.json from the vault's projects\rust\*.md)
#  10. deploy.ps1                (ship to bluefiiish.github.io/rust-companion)
#
# Usage:  powershell -NoProfile -ExecutionPolicy Bypass -File tools\wipe-refresh.ps1
#         add -SkipDeploy to rebuild data without pushing.

param([switch]$SkipDeploy)

$ErrorActionPreference = "Stop"
$Tools = $PSScriptRoot
$AppDir = Split-Path -Parent $Tools
$Scratch = Join-Path $env:LOCALAPPDATA ("rust-companion-refresh\" + (Get-Date -Format "yyyy-MM"))
New-Item -ItemType Directory -Force -Path $Scratch | Out-Null
$Headers = @{ "User-Agent" = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/126 Safari/537.36" }

Write-Host "== Rust Companion wipe refresh =="
Write-Host ("Scratch: " + $Scratch)

function Fail($msg) { Write-Host ("FAILED: " + $msg); exit 1 }

function Fetch($url, $outFile, $minBytes) {
    Write-Host ("  GET " + $url)
    try {
        Invoke-WebRequest -Uri $url -Headers $Headers -OutFile $outFile -TimeoutSec 120 -UseBasicParsing
    } catch {
        Fail ("download failed: " + $url + " -> " + $_.Exception.Message)
    }
    if (-not (Test-Path $outFile) -or ((Get-Item $outFile).Length -lt $minBytes)) {
        Fail ("download too small (<" + $minBytes + " bytes): " + $outFile)
    }
}

function RunPy($script, $args2) {
    Write-Host ("== python " + $script + " " + $args2)
    & python (Join-Path $Tools $script) $args2
    if ($LASTEXITCODE -ne 0) { Fail ($script + " exited " + $LASTEXITCODE) }
}

# ---- 1-3: source downloads ----
Write-Host "== [1/10] rusthelp item list"
Fetch "https://rusthelp.com/tools/admin/item-list" (Join-Path $Scratch "itemlist.html") 500000

Write-Host "== [2/10] SzyMig item JSON (category/rarity enrichment)"
Fetch "https://raw.githubusercontent.com/SzyMig/Rust-item-list-JSON/main/Rust-Items.json" (Join-Path $Scratch "szymig.json") 100000

Write-Host "== [3/10] rusthelp tech tree"
Fetch "https://rusthelp.com/tools/techtree" (Join-Path $Scratch "tt.html") 100000

# ---- 4: items ----
Write-Host "== [4/10] build_items.py"
RunPy "build_items.py" $Scratch

# ---- 5: new item icons ----
Write-Host "== [5/10] item icons (new only)"
& powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Tools "download_images.ps1") -IdsFile (Join-Path $Scratch "image_ids.txt") -OutDir (Join-Path $AppDir "img\items")
if ($LASTEXITCODE -ne 0) { Fail "download_images.ps1 failed" }

# ---- 6: tech tree ----
Write-Host "== [6/10] build_techtree.py"
RunPy "build_techtree.py" $Scratch
$ttMissing = Join-Path $Scratch "tt_missing_icons.txt"
if ((Test-Path $ttMissing) -and ((Get-Item $ttMissing).Length -gt 0)) {
    Write-Host "  fetching icons the tech tree found missing..."
    & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Tools "download_images.ps1") -IdsFile $ttMissing -OutDir (Join-Path $AppDir "img\items")
    if ($LASTEXITCODE -ne 0) { Fail "download_images.ps1 (techtree icons) failed" }
}

# ---- 7: craft pages (resumable - existing good pages are skipped) ----
Write-Host "== [7/10] craft pages (~1000 item pages, takes a while)"
$slugsFile = Join-Path $Scratch "slugs.txt"
& python -c "import json,sys; items=json.load(open(sys.argv[1],encoding='utf-8')); open(sys.argv[2],'w').write('\n'.join(i['slug'] for i in items))" (Join-Path $AppDir "data\items.json") $slugsFile
if ($LASTEXITCODE -ne 0) { Fail "could not derive slug list from data\items.json" }
& powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Tools "download_craftpages.ps1") -SlugsFile $slugsFile -OutDir (Join-Path $Scratch "craftpages")
if ($LASTEXITCODE -ne 0) { Fail "download_craftpages.ps1 failed" }

# ---- 8: recipes ----
Write-Host "== [8/10] build_recipes.py"
RunPy "build_recipes.py" $Scratch

# ---- 9: wiki ----
Write-Host "== [9/10] build_wiki.py"
RunPy "build_wiki.py" ""

# ---- 10: deploy ----
if ($SkipDeploy) {
    Write-Host "== [10/10] deploy SKIPPED (-SkipDeploy)"
} else {
    Write-Host "== [10/10] deploy"
    & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Tools "deploy.ps1")
    if ($LASTEXITCODE -ne 0) { Fail "deploy.ps1 failed" }
}

Write-Host "== Wipe refresh complete =="
