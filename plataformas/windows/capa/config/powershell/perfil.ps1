# ── TermStudy · PowerShell de la pestaña 🐌 Terminal (Windows) ─────────
# Lo carga ts-shell (powershell -NoProfile -File este archivo): el perfil de
# PowerShell del usuario no se lee ni se toca. Prompt de starship, saludo con
# el comando del día y las órdenes del Estudio (ayuda, tema, bienvenida).

$ErrorActionPreference = 'Continue'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$TS = $env:TERMSTUDY
if (-not $TS) { $TS = Join-Path $HOME '.local\share\termstudy' }
$PY = Join-Path $TS 'opt\python\python.exe'
$BIN = Join-Path $TS 'bin'

function ayuda { & $PY (Join-Path $BIN 'ts-ayuda') @args }
function tema { & $PY (Join-Path $BIN 'ts-tema') @args }
function repasar { & $PY (Join-Path $BIN 'repasar') @args }

function bienvenida {
    $hoy = (Get-Date).ToString('dddd d \de MMMM', [Globalization.CultureInfo]::GetCultureInfo('es-ES'))
    Write-Host ''
    Write-Host '  @ESTUDIO_EMOJI@  ' -NoNewline
    Write-Host '¡Hola, @PERSONA_NOMBRE@!' -ForegroundColor Yellow -NoNewline
    Write-Host "  $hoy" -ForegroundColor DarkGray
    Write-Host ''
    Write-Host '  📚 Tus apuntes: ~\Estudio  ·  escribe ' -NoNewline
    Write-Host 'ayuda' -ForegroundColor Yellow -NoNewline
    Write-Host ' si te pierdes'
    $lista = Join-Path $TS 'datos\comandos-del-dia.txt'
    if (Test-Path $lista) {
        $lineas = @(Get-Content $lista -Encoding UTF8 | Where-Object { $_.Trim() })
        if ($lineas.Count -gt 0) {
            $l = $lineas[(Get-Date).DayOfYear % $lineas.Count]
            $orden, $que = $l -split '\|', 2
            Write-Host '  💡 Comando del día: ' -NoNewline
            Write-Host $orden -ForegroundColor Yellow -NoNewline
            Write-Host "  $que" -ForegroundColor DarkGray
        }
    }
    Write-Host ''
}

$starship = Join-Path $TS 'opt\starship.exe'
if (Test-Path $starship) { Invoke-Expression (& $starship init powershell --print-full-init | Out-String) }
Set-Location (Join-Path $HOME 'Estudio') -ErrorAction SilentlyContinue
bienvenida
