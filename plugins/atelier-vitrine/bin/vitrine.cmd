@echo off
rem vitrine sous Windows, hors de Git Bash (textured.py --ouvrir, cmd, PowerShell) : pas de terminal-browser ici.
rem Dans un volet Rex, rex open ouvre la page dans le navigateur de l'ordinateur ou tourne l'app Rex ;
rem sinon, le navigateur de ce PC. Messages sans accents : la console cmd ne lit pas l'UTF-8.
setlocal
if "%~1"=="" (
  echo usage : vitrine ^<fichier^|url^> 1>&2
  exit /b 2
)
if /i "%~1"=="--fermer" (
  echo vitrine : pas de panneau ici
  exit /b 0
)
if /i "%~1"=="--etat" (
  if defined REX_BLOCK (echo pas de panneau ici : rex open, dans le navigateur de l'ordinateur ou tourne l'app Rex) else (echo pas de panneau ici : navigateur de ce PC)
  exit /b 0
)
if defined REX_BLOCK (
  rex open "%~1"
  if not errorlevel 1 (
    echo vitrine : %~1 ouvert dans le navigateur de l'ordinateur ou tourne l'app Rex
    exit /b 0
  )
)
start "" "%~1"
echo vitrine : %~1 ouvert dans le navigateur de ce PC
