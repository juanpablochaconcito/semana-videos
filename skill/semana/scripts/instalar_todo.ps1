# Instala y verifica todo lo que necesita /semana. Sin acentos: PowerShell 5.1 los lee mal sin BOM.
#   instalar_todo.ps1 [-Base C]     crea carpetas y revisa. Salida 0 = listo, 2 = falta algo.
#   instalar_todo.ps1 -Instalar     ademas instala o descarga lo que falte.
#   instalar_todo.ps1 -Reinstalar   como -Instalar, y renueva los programas (guarda copia .bak).
# La carpeta base se toma de -Base o de base.txt junto a la skill. No borra archivos del usuario.
param(
    [switch]$Instalar,
    [switch]$Reinstalar,
    [string]$Base,
    [string]$Redes = 'youtube,facebook'
)
if ($Reinstalar) { $Instalar = $true }

$Skill = Split-Path $PSScriptRoot -Parent
$notaBase = Join-Path $Skill 'base.txt'
if (-not $Base) {
    if (Test-Path -LiteralPath $notaBase) { $Base = (Get-Content -LiteralPath $notaBase -Encoding utf8 -TotalCount 1).Trim() }
    else { $Base = Join-Path ([Environment]::GetFolderPath('Desktop')) 'semana-videos' }
}
New-Item -ItemType Directory -Force -Path $Base | Out-Null
$Base = (Resolve-Path -LiteralPath $Base).ProviderPath
Set-Content -LiteralPath $notaBase -Value $Base -Encoding utf8

$Animado = Join-Path $Base 'trabajo\stickman'
$Reddit = Join-Path $Base 'trabajo\reddit'
$Referencias = Join-Path $Base 'referencias'
$Fondos = Join-Path $Referencias 'fondos'
$ExtVideo = '.mp4', '.mov', '.mkv', '.webm'
$script:pendientes = @()

function Add-Pendiente($texto) {
    $script:pendientes += $texto
    Write-Host "[FALTA] $texto" -ForegroundColor Yellow
}
function Get-Videos($carpeta) {
    @(Get-ChildItem -LiteralPath $carpeta -File -ErrorAction SilentlyContinue | Where-Object { $ExtVideo -contains $_.Extension.ToLower() })
}
function New-Nota($carpeta, $lineas) {
    $nota = Join-Path $carpeta 'LEEME.txt'
    if (-not (Test-Path -LiteralPath $nota)) { Set-Content -LiteralPath $nota -Value $lineas -Encoding utf8 }
}

Write-Host "Carpeta base: $Base"
Write-Host '== 1. Programas y dependencias =='
$argumentos = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "$PSScriptRoot\instalar.ps1")
if ($Instalar) { $argumentos += '-Instalar' }
& powershell @argumentos
if ($LASTEXITCODE -ne 0) { Add-Pendiente 'Dependencias de video (ver lista de arriba)' }
$env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Host 'Sin Python no se puede continuar. Ejecuta con -Instalar.' -ForegroundColor Red
    exit 2
}
if ($Instalar) {
    if ($Reinstalar) { & python -m pip install --disable-pip-version-check --force-reinstall --no-deps piper-tts }
    & python -m pip install --disable-pip-version-check --quiet piper-tts openpyxl
}

Write-Host ''
Write-Host '== 2. Carpetas =='
& python "$PSScriptRoot\preparar.py" --raiz "$Animado" | Out-Null
if ($LASTEXITCODE -ne 0) { Add-Pendiente "No se pudo preparar $Animado" }
$carpetas = @('trabajo\reddit\guiones', 'trabajo\reddit\voces', 'trabajo\reddit\musica', 'trabajo\reddit\publicaciones',
    'trabajo\reddit\pruebas', 'referencias\stickman', 'referencias\reddit', 'referencias\fondos',
    'videos_finales\stickman\shorts', 'videos_finales\stickman\largos', 'videos_finales\reddit\shorts',
    'videos_finales\reddit\largos', 'videos_finales\reddit\miniaturas', 'por_subir', 'semana')
foreach ($c in $carpetas) { New-Item -ItemType Directory -Force -Path (Join-Path $Base $c) | Out-Null }
foreach ($f in 'crear_video.py', 'verificar.py') {
    $origen = Join-Path $Skill "reddit\$f"
    $destino = Join-Path $Reddit $f
    if (-not (Test-Path -LiteralPath $destino)) { Copy-Item -LiteralPath $origen -Destination $destino }
    elseif ((Get-FileHash -LiteralPath $origen).Hash -ne (Get-FileHash -LiteralPath $destino).Hash) {
        if ($Reinstalar) {
            Copy-Item -LiteralPath $destino -Destination "$destino.$(Get-Date -Format yyyyMMdd_HHmmss).bak"
            Copy-Item -LiteralPath $origen -Destination $destino -Force
        }
        else { Write-Host "[AVISO] $f es distinto al de la skill (se renueva con -Reinstalar)" }
    }
}
foreach ($par in @(@('LICENCIAS.md', $Fondos), @('LICENCIAS_VOCES.md', (Join-Path $Reddit 'voces')))) {
    $destino = Join-Path $par[1] $par[0]
    if (-not (Test-Path -LiteralPath $destino)) { Copy-Item -LiteralPath (Join-Path $Skill "reddit\$($par[0])") -Destination $destino }
}
New-Nota (Join-Path $Referencias 'stickman') @(
    'VIDEOS DE REFERENCIA - STICKMAN (video animado)',
    'Pon aqui de 2 a 3 shorts verticales (mp4) con el estilo que quieres: dibujo, ritmo, fondos y narracion.',
    'La imagen del personaje NO va aqui: se sube dentro del proyecto de Google Flow.')
New-Nota (Join-Path $Referencias 'reddit') @(
    'VIDEOS DE REFERENCIA - HISTORIAS DE REDDIT',
    'Pon aqui de 2 a 3 videos (mp4) con el estilo que quieres: subtitulos, ritmo, voz y musica.',
    'Solo se analizan; nunca se publican ni se copia su contenido.')
New-Nota $Fondos @(
    'VIDEOS DE FONDO - HISTORIAS DE REDDIT',
    'Pon aqui al menos 1 video vertical (shorts) y 1 horizontal (video largo), con licencia CC BY comprobada.',
    'En LICENCIAS.md estan los enlaces recomendados; anota ahi los que agregues.')
$notaPrincipal = Join-Path $Base 'LEEME.txt'
if (-not (Test-Path -LiteralPath $notaPrincipal)) {
    Set-Content -LiteralPath $notaPrincipal -Encoding utf8 -Value @(
        'calendario_publicacion.xlsx  dias, horas y redes (editalo aqui)',
        'referencias\                 tus videos de ejemplo y los fondos de Reddit',
        'videos_finales\              videos terminados: stickman y reddit, cada uno en shorts y largos',
        'por_subir\                   lo que falta subir a mano',
        'trabajo\                     archivos de produccion (no hace falta tocarlos)',
        'semana\                      plan y estado de cada semana')
}
& python "$PSScriptRoot\calendario.py" crear --base "$Base" --redes "$Redes"
if ($LASTEXITCODE -ne 0) { Add-Pendiente 'Excel de publicacion' }
Write-Host "[ OK  ] Carpetas en $Base"

Write-Host ''
Write-Host '== 3. Voces y programas de Reddit =='
$url = 'https://huggingface.co/rhasspy/piper-voices/resolve/main'
$voces = @{ 'es_ES-davefx-medium' = 'es/es_ES/davefx/medium'; 'es_AR-daniela-high' = 'es/es_AR/daniela/high' }
foreach ($voz in $voces.Keys) {
    foreach ($archivo in "$voz.onnx", "$voz.onnx.json") {
        $destino = Join-Path $Reddit "voces\$archivo"
        if ($Instalar -and -not (Test-Path -LiteralPath $destino)) {
            Write-Host "Descargando $archivo ..."
            & curl.exe -sSfL --retry 4 --retry-all-errors -o "$destino.parcial" "$url/$($voces[$voz])/$archivo"
            if ($LASTEXITCODE -eq 0) { Move-Item -LiteralPath "$destino.parcial" -Destination $destino }
        }
    }
}
& python "$Reddit\verificar.py"
if ($LASTEXITCODE -ne 0) { Add-Pendiente 'Historias de Reddit (ver lista de arriba)' }

Write-Host ''
Write-Host '== 4. Videos que pone el usuario =='
foreach ($tipo in 'stickman', 'reddit') {
    $carpeta = Join-Path $Referencias $tipo
    $n = (Get-Videos $carpeta).Count
    if ($n) { Write-Host "[ OK  ] Referencias ${tipo}: $n video(s)" -ForegroundColor Green }
    else { Add-Pendiente "Videos de referencia ${tipo}: copialos en $carpeta" }
}
$vertical = 0; $horizontal = 0
if (Get-Command ffprobe -ErrorAction SilentlyContinue) {
    foreach ($f in (Get-Videos $Fondos)) {
        $medida = "$(& ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0 $f.FullName)".Split(',')
        if ([int]$medida[1] -gt [int]$medida[0]) { $vertical++ } else { $horizontal++ }
    }
}
if ($vertical -and $horizontal) { Write-Host "[ OK  ] Fondos: $vertical vertical(es), $horizontal horizontal(es)" -ForegroundColor Green }
else { Add-Pendiente "Fondos con licencia (vertical: $vertical, horizontal: $horizontal) en $Fondos" }

Write-Host ''
if ($script:pendientes.Count) {
    Write-Host "Pendiente: $($script:pendientes.Count)" -ForegroundColor Yellow
    $script:pendientes | ForEach-Object { Write-Host " - $_" }
    exit 2
}
Write-Host 'Equipo y carpetas listos. Falta confirmar las cuentas (Flow y redes) en el navegador.' -ForegroundColor Green
exit 0
