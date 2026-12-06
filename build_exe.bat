@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\pyinstaller.exe" (
    echo [ERRO] Ambiente virtual .venv ou PyInstaller nao encontrado em ".venv\Scripts\pyinstaller.exe".
    echo Crie o ambiente virtual e instale as dependencias de requirements.txt antes de compilar.
    pause
    exit /b 1
)

echo Iniciando compilacao de Calculadora_de_CRG.exe...
call ".venv\Scripts\activate.bat"
".venv\Scripts\pyinstaller.exe" --noconfirm --clean --noconsole --onefile --collect-all customtkinter --name Calculadora_de_CRG main.py

if errorlevel 1 (
    echo.
    echo [ERRO] Falha ao compilar o executavel.
    pause
    exit /b %errorlevel%
)

echo.
echo [OK] Executavel gerado com sucesso em dist\Calculadora_de_CRG.exe
pause
