# Download all Rust item icons from rusthelp CDN into app/img/items/.
# Plain ASCII only. Uses a Referer header (CDN hotlink-protected).
param(
    [string]$IdsFile,
    [string]$OutDir
)
$ErrorActionPreference = "Continue"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocol]::Tls12
if (-not (Test-Path $OutDir)) { New-Item -ItemType Directory -Path $OutDir -Force | Out-Null }

$ids = Get-Content $IdsFile | Where-Object { $_.Trim() -ne "" }
$headers = @{
    "Referer"    = "https://rusthelp.com/"
    "User-Agent" = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/126 Safari/537.36"
}
$ok = 0; $fail = 0; $skip = 0; $i = 0
$failed = @()
foreach ($id in $ids) {
    $i++
    $out = Join-Path $OutDir ("$id.webp")
    if ((Test-Path $out) -and ((Get-Item $out).Length -gt 100)) { $skip++; continue }
    $url = "https://cdn.rusthelp.com/images/thumbnails/$id.webp"
    try {
        Invoke-WebRequest -Uri $url -Headers $headers -OutFile $out -TimeoutSec 30 -UseBasicParsing
        if ((Get-Item $out).Length -gt 100) { $ok++ } else { $fail++; $failed += $id; Remove-Item $out -ErrorAction SilentlyContinue }
    }
    catch {
        $fail++; $failed += $id
    }
    if ($i % 100 -eq 0) { Write-Host "  $i / $($ids.Count)  (ok=$ok skip=$skip fail=$fail)" }
}
Write-Host "DONE  total=$($ids.Count)  ok=$ok  skip=$skip  fail=$fail"
if ($failed.Count -gt 0) {
    $failed | Set-Content (Join-Path (Split-Path $OutDir) "failed_ids.txt")
    Write-Host "wrote failed_ids.txt ($($failed.Count))"
}
