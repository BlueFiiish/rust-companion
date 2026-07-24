# deploy.ps1 - ship the Rust Companion app/ folder to the public GitHub Pages repo.
# Repo: https://github.com/BlueFiiish/rust-companion (branch main, served by GitHub Pages).
# Plain ASCII only. Idempotent: no source changes = no commit.
#
# What it does:
#   1. Finds (or clones) a local clone of BlueFiiish/rust-companion.
#   2. Computes a short content hash over the app source (html/css/js/data/manifest).
#   3. Robocopy-mirrors app/ into the clone (except .git).
#   4. Rewrites the clone's sw.js VERSION to rc-<hash8> so clients pick up the update.
#   5. git add/commit/push with a Norton-tolerant retry loop (3 attempts, 5s apart).
#
# Usage:  powershell -NoProfile -ExecutionPolicy Bypass -File tools\deploy.ps1

$ErrorActionPreference = "Stop"
$AppDir = Split-Path -Parent $PSScriptRoot
$RepoUrl = "https://github.com/BlueFiiish/rust-companion.git"

Write-Host "== Rust Companion deploy =="
Write-Host ("App source: " + $AppDir)

# ---- 1) locate or clone the public repo ----
$candidates = @(
    (Join-Path $env:LOCALAPPDATA "rust-companion-deploy"),
    (Join-Path $env:USERPROFILE "rust-companion"),
    (Join-Path $env:USERPROFILE "Desktop\rust-companion"),
    (Join-Path $env:USERPROFILE "repos\rust-companion"),
    "C:\Vault\rust-companion"
)
$Clone = $null
foreach ($c in $candidates) {
    if (Test-Path (Join-Path $c ".git")) {
        $rem = (cmd /c ("git -C """ + $c + """ remote -v 2>nul") | Out-String)
        if ($rem -match "BlueFiiish/rust-companion") { $Clone = $c; break }
    }
}
if (-not $Clone) {
    $Clone = Join-Path $env:LOCALAPPDATA "rust-companion-deploy"
    if (-not (Test-Path (Join-Path $Clone ".git"))) {
        Write-Host ("No existing clone found - cloning to " + $Clone)
        git clone $RepoUrl $Clone
        if ($LASTEXITCODE -ne 0) { throw "git clone failed (exit $LASTEXITCODE)" }
    }
}
Write-Host ("Deploy clone: " + $Clone)

# sync the clone first so we never push on top of a stale base
# (git chatters on stderr; under EAP=Stop a PS-side 2> redirect would turn that
#  into a terminating NativeCommandError, so route stderr through cmd /c instead)
cmd /c ("git -C """ + $Clone + """ fetch origin 2>nul") | Out-Null
if ($LASTEXITCODE -ne 0) { throw "git fetch failed (exit $LASTEXITCODE)" }
cmd /c ("git -C """ + $Clone + """ checkout main 2>nul") | Out-Null
cmd /c ("git -C """ + $Clone + """ reset --hard origin/main 2>nul") | Out-Null
if ($LASTEXITCODE -ne 0) { throw "git reset to origin/main failed (exit $LASTEXITCODE)" }

# ---- 2) content hash over the app source ----
$hashInput = New-Object System.Text.StringBuilder
$srcFiles = Get-ChildItem -Path $AppDir -Recurse -File |
    Where-Object {
        $_.FullName -notmatch '\\tools\\' -and
        ($_.Extension -in ".html", ".css", ".js", ".json", ".webmanifest")
    } |
    Sort-Object { $_.FullName.Substring($AppDir.Length).ToLower() }
if ($srcFiles.Count -lt 5) { throw ("Suspiciously few source files found: " + $srcFiles.Count) }
foreach ($f in $srcFiles) {
    $rel = $f.FullName.Substring($AppDir.Length)
    $md = Get-FileHash -Path $f.FullName -Algorithm SHA256
    [void]$hashInput.Append($rel + ":" + $md.Hash + ";")
}
$sha = [System.Security.Cryptography.SHA256]::Create()
$bytes = [System.Text.Encoding]::UTF8.GetBytes($hashInput.ToString())
$digest = ($sha.ComputeHash($bytes) | ForEach-Object { $_.ToString("x2") }) -join ""
$Version = "rc-" + $digest.Substring(0, 8)
Write-Host ("Source files hashed: " + $srcFiles.Count + "  ->  VERSION " + $Version)

# ---- 3) mirror app/ into the clone ----
robocopy $AppDir $Clone /MIR /XD (Join-Path $Clone ".git") __pycache__ /NFL /NDL /NJH /NJS /NP | Out-Null
if ($LASTEXITCODE -ge 8) { throw ("robocopy failed (exit " + $LASTEXITCODE + ")") }

# ---- 4) stamp the service-worker version in the clone ----
$swPath = Join-Path $Clone "sw.js"
if (-not (Test-Path $swPath)) { throw "sw.js missing from clone after copy" }
$sw = Get-Content -Path $swPath -Raw
$sw2 = $sw -replace "const VERSION = '[^']*';", ("const VERSION = '" + $Version + "';")
if ($sw2 -notmatch [regex]::Escape($Version)) { throw "failed to stamp VERSION into sw.js" }
Set-Content -Path $swPath -Value $sw2 -Encoding UTF8 -NoNewline

# ---- 5) commit + push (Norton-tolerant retry) ----
# repo-local identity (no global identity is set on this machine)
git -C $Clone config user.name "Josiah Meyen" | Out-Null
git -C $Clone config user.email "josiahmeyen@gmail.com" | Out-Null
git -C $Clone add -A
$dirty = (git -C $Clone status --porcelain | Out-String).Trim()
if (-not $dirty) {
    Write-Host ("No changes - " + $Version + " already deployed. Done.")
    exit 0
}
git -C $Clone commit -m ("deploy " + $Version)
if ($LASTEXITCODE -ne 0) { throw "git commit failed (exit $LASTEXITCODE)" }

$pushed = $false
for ($i = 1; $i -le 3; $i++) {
    git -C $Clone push origin main
    if ($LASTEXITCODE -eq 0) { $pushed = $true; break }
    Write-Host ("push attempt " + $i + " failed (exit " + $LASTEXITCODE + "), retrying in 5s...")
    Start-Sleep -Seconds 5
}
if (-not $pushed) { throw "git push failed after 3 attempts" }
Write-Host ("Deployed " + $Version + " to " + $RepoUrl)
Write-Host "GitHub Pages usually goes live within 1-2 minutes."
