@echo off
setlocal
cd /d "%~dp0"
title Dema, millor - Diario 0 a 10
echo Preparando Dema, millor. Manten esta ventana abierta...
if not exist "iniciar.py" goto missing
if not exist "dades\model.json" goto missing
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
set "PYTHONDONTWRITEBYTECODE=1"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" iniciar.py %*
  goto result
)
for %%P in (14 13 12 11) do (
  if exist "%USERPROFILE%\AppData\Local\Python\pythoncore-3.%%P-64\python.exe" (
    "%USERPROFILE%\AppData\Local\Python\pythoncore-3.%%P-64\python.exe" iniciar.py %*
    goto result
  )
  if exist "%LOCALAPPDATA%\Python\pythoncore-3.%%P-64\python.exe" (
    "%LOCALAPPDATA%\Python\pythoncore-3.%%P-64\python.exe" iniciar.py %*
    goto result
  )
  if exist "%LOCALAPPDATA%\Programs\Python\Python3%%P\python.exe" (
    "%LOCALAPPDATA%\Programs\Python\Python3%%P\python.exe" iniciar.py %*
    goto result
  )
)
py -3 -c "import sys; sys.exit(sys.version_info<(3,11))" >nul 2>nul
if not errorlevel 1 (
  py -3 iniciar.py %*
  goto result
)
python -c "import sys; sys.exit(sys.version_info<(3,11))" >nul 2>nul
if not errorlevel 1 (
  python iniciar.py %*
  goto result
)
echo Necesitas Python 3.11 o posterior. Consulta LEEME.md.
pause
exit /b 1
:missing
echo No se encuentra la carpeta completa. Extrae todo el ZIP antes de abrir INICIAR.cmd.
pause
exit /b 1
:result
if errorlevel 1 (
  echo No se pudo iniciar. Consulta el mensaje anterior y LEEME.md.
  pause
  exit /b 1
)
endlocal
