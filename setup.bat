@echo off
REM ====================================
REM Setup Script para Windows
REM Financial Sentiment GraphRAG
REM ====================================

echo.
echo ========================================
echo   FINANCIAL SENTIMENT GRAPHRAG SETUP
echo ========================================
echo.

REM Verificar Python
echo [1/6] Verificando Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python no encontrado
    echo Por favor instala Python 3.11+ desde https://www.python.org/
    pause
    exit /b 1
)
python --version
echo [OK] Python instalado
echo.

REM Crear entorno virtual
echo [2/6] Creando entorno virtual...
if not exist "venv" (
    python -m venv venv
    echo [OK] Entorno virtual creado
) else (
    echo [OK] Entorno virtual ya existe
)
echo.

REM Activar entorno virtual
echo [3/6] Activando entorno virtual...
call venv\Scripts\activate.bat
echo [OK] Entorno virtual activado
echo.

REM Instalar dependencias
echo [4/6] Instalando dependencias...
echo Esto puede tardar varios minutos...
python -m pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Error instalando dependencias
    pause
    exit /b 1
)
echo [OK] Dependencias instaladas
echo.

REM Ejecutar setup inicial
echo [5/6] Ejecutando configuracion inicial...
python scripts\setup_initial.py
if errorlevel 1 (
    echo [ERROR] Error en configuracion inicial
    pause
    exit /b 1
)
echo.

REM Verificar instalacion
echo [6/6] Verificando instalacion...
python main.py --version
if errorlevel 1 (
    echo [WARNING] No se pudo verificar la instalacion
) else (
    echo [OK] Instalacion verificada
)
echo.

echo ========================================
echo   INSTALACION COMPLETADA
echo ========================================
echo.
echo PROXIMOS PASOS:
echo 1. Edita el archivo .env con tus API keys
echo 2. Inicia Docker Desktop
echo 3. Ejecuta: docker-compose up -d
echo 4. Ejecuta: python scripts\download_models.py
echo 5. Prueba el sistema: python main.py --help
echo.
echo Para activar el entorno virtual en el futuro:
echo    venv\Scripts\activate.bat
echo.

pause
