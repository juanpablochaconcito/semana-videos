# Revisa (y con -Instalar, instala) todo lo que necesita /crearvideoanimado en Windows.
# Sin acentos a proposito: PowerShell 5.1 los lee mal en archivos sin BOM.
#   instalar.ps1            solo revisa. Salida 0 = todo listo, 2 = falta algo.
#   instalar.ps1 -Instalar  instala lo que falte y vuelve a revisar.
param([switch]$Instalar)

$Paquetes = @{ 'PIL' = 'pillow'; 'cv2' = 'opencv-python'; 'numpy' = 'numpy'; 'faster_whisper' = 'faster-whisper'; 'openpyxl' = 'openpyxl' }

function Update-RutaSesion {
    $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
}

function Test-Python {
    if (-not (Get-Command python -ErrorAction SilentlyContinue)) { return $false }
    $v = & python -c "import sys; print(int(sys.version_info >= (3, 10)))" 2>$null
    return ("$v".Trim() -eq '1')
}

function Get-Faltantes {
    $falta = @()
    $python = Test-Python
    if (-not $python) { $falta += 'python' }
    if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue) -or -not (Get-Command ffprobe -ErrorAction SilentlyContinue)) { $falta += 'ffmpeg' }
    foreach ($modulo in $Paquetes.Keys) {
        $ok = $false
        if ($python) {
            $r = & python -c "import importlib.util as u; print(int(u.find_spec('$modulo') is not None))" 2>$null
            $ok = ("$r".Trim() -eq '1')
        }
        if (-not $ok) { $falta += $Paquetes[$modulo] }
    }
    $cache = if ($env:HF_HOME) { "$env:HF_HOME\hub" } else { "$env:USERPROFILE\.cache\huggingface\hub" }
    $modeloOk = Get-ChildItem "$cache\models--Systran--faster-whisper-small" -Recurse -Filter model.bin -ErrorAction SilentlyContinue
    if (-not $modeloOk) { $falta += 'modelo-voz' }
    if (-not (Test-Path "$env:WINDIR\Fonts\ariblk.ttf")) { $falta += 'fuente-arial-black' }
    return $falta
}

function Show-Estado($falta) {
    $todo = @('python', 'ffmpeg') + @($Paquetes.Values) + @('modelo-voz', 'fuente-arial-black')
    foreach ($item in $todo) {
        if ($falta -contains $item) { Write-Host "[FALTA] $item" -ForegroundColor Yellow }
        else { Write-Host "[ OK  ] $item" -ForegroundColor Green }
    }
}

Update-RutaSesion
$falta = @(Get-Faltantes)
Show-Estado $falta
if ($falta.Count -eq 0) { Write-Host 'Todo listo.'; exit 0 }

if (-not $Instalar) {
    Write-Host ''
    Write-Host 'Para instalar lo que falta vuelve a ejecutar este script con -Instalar.'
    Write-Host 'Tamanos aproximados: python 30 MB, ffmpeg 200 MB, paquetes 300 MB, modelo de voz 500 MB.'
    exit 2
}

if (($falta -contains 'python') -or ($falta -contains 'ffmpeg')) {
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
        Write-Host 'No hay winget. Instala "App Installer" desde Microsoft Store y repite.' -ForegroundColor Red
        exit 1
    }
    if ($falta -contains 'python') { winget install --id Python.Python.3.12 -e --source winget }
    if ($falta -contains 'ffmpeg') { winget install --id Gyan.FFmpeg -e --source winget }
    Update-RutaSesion
}

if (-not (Test-Python)) {
    Write-Host 'Python 3.10+ sigue sin aparecer. Cierra y abre la consola y repite.' -ForegroundColor Red
    exit 1
}
$pip = @($falta | Where-Object { @($Paquetes.Values) -contains $_ })
if ($pip.Count) { & python -m pip install --disable-pip-version-check @pip }

if ((Get-Faltantes) -contains 'modelo-voz') {
    Write-Host 'Descargando el modelo de voz (una sola vez)...'
    & python -W ignore -c "from faster_whisper import WhisperModel; WhisperModel('small', device='cpu', compute_type='int8')"
}

Write-Host ''
$falta = @(Get-Faltantes)
Show-Estado $falta
if ($falta.Count) { exit 2 }
Write-Host 'Todo listo.'
exit 0
