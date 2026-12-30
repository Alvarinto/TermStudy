@echo off
rem TermStudy - instalar en Windows (doble clic). Sin administrador: todo va
rem en tu carpeta personal. Si Windows avisa de que protegio el equipo, pulsa
rem "Mas informacion" y "Ejecutar de todas formas" (ver docs\windows.md).
chcp 65001 >nul
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0plataformas\windows\instalar.ps1" %*
echo.
pause
