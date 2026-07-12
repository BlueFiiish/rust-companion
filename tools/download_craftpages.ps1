# Download rusthelp item pages (for craft-recipe extraction) into a temp dir. Plain ASCII.
param([string]$SlugsFile, [string]$OutDir)
$ErrorActionPreference = "Continue"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocol]::Tls12
if (-not (Test-Path $OutDir)) { New-Item -ItemType Directory -Path $OutDir -Force | Out-Null }
$slugs = Get-Content $SlugsFile | Where-Object { $_.Trim() -ne "" }
$headers = @{ "User-Agent" = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/126 Safari/537.36" }
$ok = 0; $fail = 0; $i = 0; $failed = @()
foreach ($slug in $slugs) {
    $i++
    $out = Join-Path $OutDir ("$slug.html")
    if ((Test-Path $out) -and ((Get-Item $out).Length -gt 5000)) { $ok++; continue }
    try {
        Invoke-WebRequest -Uri "https://rusthelp.com/items/$slug" -Headers $headers -OutFile $out -TimeoutSec 40 -UseBasicParsing
        if ((Get-Item $out).Length -gt 5000) { $ok++ } else { $fail++; $failed += $slug }
    } catch { $fail++; $failed += $slug }
    if ($i % 25 -eq 0) { Write-Host "  $i / $($slugs.Count) (ok=$ok fail=$fail)" }
}
Write-Host "DONE total=$($slugs.Count) ok=$ok fail=$fail"
if ($failed.Count -gt 0) { $failed | Set-Content (Join-Path (Split-Path $OutDir) "craft_failed.txt") }
