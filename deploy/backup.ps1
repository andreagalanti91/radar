# Backup completo del repository (Windows, PowerShell). Guida: BACKUP.md. Richiesta dell'utente del 05/12/2026.
# Uso:   powershell -ExecutionPolicy Bypass -File backup.ps1 "<cartella di uscita>"
#        es. "G:\Il mio Drive\Radar backup" (cartella di Google Drive sul computer)
# Crea:  radar-AAAA-MM-GG.bundle (tutti i rami e tutta la cronologia) e radar-AAAA-MM-GG.manifest.txt
# Tiene le ultime $env:RADAR_BACKUP_TIENI copie (predefinito 7). Esce con errore, senza cancellare nulla, se il bundle non è valido.
# Non legge né scrive segreti.
param([Parameter(Mandatory = $true)][string]$Out)
$ErrorActionPreference = "Stop"
$Remote = if ($env:RADAR_REMOTE) { $env:RADAR_REMOTE } else { "https://github.com/andreagalanti91/radar" }
$Tieni = if ($env:RADAR_BACKUP_TIENI) { [int]$env:RADAR_BACKUP_TIENI } else { 7 }
if ($Tieni -lt 1) { $Tieni = 1 }   # almeno la copia appena fatta
$Rami = @("claude/vibrant-brahmagupta-fvv2gh", "claude/swing-strategy-review-5g3jul")
$Oggi = (Get-Date).ToUniversalTime().ToString("yyyy-MM-dd")
New-Item -ItemType Directory -Force -Path $Out | Out-Null
$Lavoro = Join-Path ([System.IO.Path]::GetTempPath()) ("radar-backup-" + [guid]::NewGuid())
try {
    git clone -q --mirror $Remote "$Lavoro\mirror.git"
    if ($LASTEXITCODE -ne 0) { throw "clone non riuscito" }
    foreach ($r in $Rami) {
        git -C "$Lavoro\mirror.git" rev-parse -q --verify "refs/heads/$r" | Out-Null
        if ($LASTEXITCODE -ne 0) { throw "ramo mancante $r" }
    }
    $B = Join-Path $Out "radar-$Oggi.bundle"
    $T = Join-Path $Out ".radar-$Oggi.bundle.tmp"
    git -C "$Lavoro\mirror.git" bundle create -q $T --all
    git -C "$Lavoro\mirror.git" bundle verify -q $T 2>$null | Out-Null
    if ($LASTEXITCODE -ne 0) { Remove-Item -Force $T -ErrorAction SilentlyContinue; throw "bundle non valido" }
    Move-Item -Force $T $B
    $Hash = (Get-FileHash -Algorithm SHA256 $B).Hash.ToLower()
    $M = Join-Path $Out "radar-$Oggi.manifest.txt"
    $righe = @(
        "Backup Radar del $Oggi (UTC $((Get-Date).ToUniversalTime().ToString('HH:mm')))",
        "origine: $Remote", "file: radar-$Oggi.bundle", "sha256: $Hash", "byte: $((Get-Item $B).Length)",
        "commit totali: $(git -C "$Lavoro\mirror.git" rev-list --all --count)", "rami:"
    ) + (git -C "$Lavoro\mirror.git" for-each-ref --format='  %(refname:short) %(objectname:short) %(committerdate:iso-strict)' refs/heads) + @(
        "ripristino: git clone radar-$Oggi.bundle radar ; cd radar ; git checkout claude/vibrant-brahmagupta-fvv2gh (vedi BACKUP.md)"
    )
    Set-Content -Encoding UTF8 -Path $M -Value $righe
    $vecchi = Get-ChildItem -Path $Out -Filter "radar-*.bundle" | Where-Object { $_.Name -match '^radar-\d{4}-\d{2}-\d{2}\.bundle$' } | Sort-Object Name
    if ($vecchi.Count -gt $Tieni) {
        $vecchi | Select-Object -First ($vecchi.Count - $Tieni) | ForEach-Object {
            Remove-Item -Force $_.FullName
            Remove-Item -Force ($_.FullName -replace '\.bundle$', '.manifest.txt') -ErrorAction SilentlyContinue
        }
    }
    Write-Output "OK $B"
} finally {
    Remove-Item -Recurse -Force $Lavoro -ErrorAction SilentlyContinue
}
