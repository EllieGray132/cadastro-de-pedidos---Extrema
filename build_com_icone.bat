@echo off
chcp 65001 > nul
setlocal EnableDelayedExpansion
title Criador de Executável - PyInstaller (ONEFILE)

REM =====================================================
REM 1. Localizar Tcl/Tk do Python
REM =====================================================
echo [1/4] Localizando arquivos Tcl/Tk...

set "TK_PATH="

for /f "delims=" %%i in ('python -c "import tkinter, os; print(os.path.dirname(tkinter.__file__))" 2^>nul') do (
    set "TK_PATH=%%i"
)

if "!TK_PATH!"=="" (
    for /f "delims=" %%i in ('py -c "import tkinter, os; print(os.path.dirname(tkinter.__file__))" 2^>nul') do (
        set "TK_PATH=%%i"
    )
)

if "!TK_PATH!"=="" (
    echo.
    echo ❌ ERRO: Tcl/Tk não encontrado.
    echo 💡 Reinstale o Python marcando "tcl/tk and IDLE".
    pause
    exit /b 1
)

echo ✅ Tcl/Tk encontrado em:
echo    !TK_PATH!

REM =====================================================
REM 2. Preparar estrutura temporária
REM =====================================================
echo.
echo [2/4] Preparando arquivos temporários...

if exist "_temp_tk" rmdir /s /q "_temp_tk" >nul 2>&1

mkdir "_temp_tk\tcl"
mkdir "_temp_tk\tk"

xcopy "!TK_PATH!\tcl8.6" "_temp_tk\tcl\tcl8.6" /E /I /Q >nul
xcopy "!TK_PATH!\tk8.6"  "_temp_tk\tk\tk8.6"   /E /I /Q >nul

if not exist "_temp_tk\tcl\tcl8.6" (
    echo ❌ ERRO ao copiar Tcl
    pause
    exit /b 1
)

if not exist "_temp_tk\tk\tk8.6" (
    echo ❌ ERRO ao copiar Tk
    pause
    exit /b 1
)

echo ✅ Tcl/Tk preparados com sucesso

REM =====================================================
REM 3. Verificar arquivos obrigatórios
REM =====================================================
echo.
echo [3/4] Verificando arquivos essenciais...

if not exist "main.py" (
    echo ❌ ERRO: main.py não encontrado
    pause
    exit /b 1
)

set "ICON_OPTION="
if exist "icon.ico" (
    set "ICON_OPTION=--icon=icon.ico"
    echo ✅ Ícone encontrado
)

REM =====================================================
REM 4. Compilação
REM =====================================================
echo.
echo ==========================================
echo 🚀 Iniciando compilação ONEFILE
echo ==========================================

if exist "build" rmdir /s /q "build" >nul 2>&1
if exist "dist"  rmdir /s /q "dist"  >nul 2>&1
if exist "Robo_Extrema_NF.spec" del "Robo_Extrema_NF.spec" >nul 2>&1

pyinstaller ^
    --onefile ^
    --noconsole ^
    --name "Robo_Extrema_NF" ^
    %ICON_OPTION% ^
    --add-data "_temp_tk\tcl;tcl" ^
    --add-data "_temp_tk\tk;tk" ^
    --hidden-import=tkinter ^
    --hidden-import=customtkinter ^
    --hidden-import=PIL ^
    --collect-all customtkinter ^
    --collect-all PIL ^
    main.py

REM =====================================================
REM Resultado
REM =====================================================
echo.
echo ==========================================
echo 📊 RESULTADO FINAL
echo ==========================================

if exist "dist\Robo_Extreama_NF.exe" (
    echo ✅ SUCESSO!
    echo.
    echo 📍 Executável criado em:
    echo %CD%\dist\Robo_Extreama_NF.exe
    echo.
    
    REM Limpeza
    if exist "_temp_tk" rmdir /s /q "_temp_tk" >nul 2>&1
) else (
    echo ❌ FALHA NA COMPILAÇÃO
    echo.
    echo 💡 Verifique se:
    echo   - PyInstaller está atualizado
    echo   - customtkinter está instalado
    echo   - PIL (Pillow) está instalado
)

echo.
pause