@echo off
rem TermStudy - desinstalar en Windows (doble clic). Tambien desde
rem Configuracion, Aplicaciones (con el nombre de tu Estudio). Tus apuntes
rem (carpeta Estudio) no se tocan. Con --todo, tus datos del Estudio van a la
rem Papelera de reciclaje.
chcp 65001 >nul
set "TS=%USERPROFILE%\.local\share\termstudy"
if not exist "%TS%\opt\python\python.exe" (
    echo No encuentro TermStudy instalado en %TS%
    pause
    exit /b 1
)
"%TS%\opt\python\python.exe" -X utf8 "%TS%\base\plataformas\windows\desinstalar.py" %*
