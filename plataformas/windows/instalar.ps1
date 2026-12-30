# ── TermStudy · arranque del instalador para Windows ───────────────────
# Lo lanza «Instalar TermStudy.cmd» (doble clic). Sin administrador: todo va
# en tu carpeta personal (~\.local\share\termstudy). Descarga el Python del
# Estudio (fijado y comprobado con su sha256) y con él ejecuta instalar.py,
# que hace el resto.
#   instalar.ps1 [-Perfil CARPETA] [-Prueba] [-Estrenar]
param(
    [string]$Perfil = "",
    [switch]$Prueba,
    [switch]$Estrenar
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$PY_URL = 'https://github.com/astral-sh/python-build-standalone/releases/download/20251014/cpython-3.12.12+20251014-x86_64-pc-windows-msvc-install_only.tar.gz'
$PY_SHA = '2d670beb3b930d30e3a13cc909923a001dbdfcb5537692d5da40b6b41643ce1c'

$TS = Join-Path $HOME '.local\share\termstudy'
$OPT = Join-Path $TS 'opt'
$PY = Join-Path $OPT 'python\python.exe'

function Fallo($texto) {
    Write-Host ''
    Write-Host "✗ $texto" -ForegroundColor Red
    exit 1
}

Write-Host '🌱 TermStudy para Windows' -ForegroundColor Yellow
if (-not [Environment]::Is64BitOperatingSystem) { Fallo 'Hace falta un Windows de 64 bits.' }
if (-not (Get-Command tar.exe -ErrorAction SilentlyContinue)) {
    Fallo 'Falta tar.exe (viene con Windows 10 1803 y posteriores): actualiza Windows y repite.'
}

if (-not (Test-Path $PY)) {
    Write-Host ''
    Write-Host '🌱 Preparando el Python del Estudio' -ForegroundColor Yellow
    New-Item -ItemType Directory -Force -Path $OPT | Out-Null
    $cache = if ($env:TS_DESCARGAS) { $env:TS_DESCARGAS } else { Join-Path $TS 'cache\descargas' }
    New-Item -ItemType Directory -Force -Path $cache | Out-Null
    $archivo = Join-Path $cache $PY_SHA
    if (-not (Test-Path $archivo) -or ((Get-FileHash $archivo -Algorithm SHA256).Hash -ne $PY_SHA.ToUpper())) {
        try {
            Invoke-WebRequest -Uri $PY_URL -OutFile "$archivo.tmp" -UseBasicParsing
        } catch {
            Fallo "No se pudo descargar Python ($($_.Exception.Message)). ¿Hay conexión a internet?"
        }
        if ((Get-FileHash "$archivo.tmp" -Algorithm SHA256).Hash -ne $PY_SHA.ToUpper()) {
            Remove-Item "$archivo.tmp" -Force
            Fallo 'El Python descargado no es el esperado.'
        }
        Move-Item "$archivo.tmp" $archivo -Force
    }
    # Trae una carpeta «python» con todo dentro: queda en opt\python.
    & tar.exe -xzf $archivo -C $OPT
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path $PY)) { Fallo 'No se pudo descomprimir Python.' }
    Write-Host '   ✓ Python 3.12' -ForegroundColor Green
}

$argumentos = @((Join-Path $PSScriptRoot 'instalar.py'))
if ($Perfil) { $argumentos += @('--perfil', $Perfil) }
if ($Prueba) { $argumentos += '--prueba' }
if ($Estrenar) { $argumentos += '--estrenar' }
$env:PYTHONUTF8 = '1'
& $PY @argumentos
exit $LASTEXITCODE
