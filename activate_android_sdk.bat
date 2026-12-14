@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

title Активация Android SDK с диска E:

echo ======================================================================
echo       ПОИСК И АКТИВАЦИЯ ANDROID SDK / NDK / JDK НА ДИСКЕ E:
echo ======================================================================
echo.
echo Сканирование диска E: на наличие оставшихся файлов Android SDK...
echo Поиск adb.exe, build-tools, NDK и Java...
echo.

set "FOUND_SDK="
set "FOUND_ADB="
set "FOUND_JDK="
set "FOUND_NDK="

rem 1. Поиск adb.exe на диске E: (глубина до 6 уровней)
for /f "usebackq delims=" %%i in (`powershell -NoProfile -ExecutionPolicy Bypass -Command "$f = Get-ChildItem -Path 'E:\' -Filter 'adb.exe' -Recurse -Depth 6 -ErrorAction SilentlyContinue | Select-Object -First 1; if ($f) { Write-Output $f.FullName }"`) do (
    set "FOUND_ADB=%%i"
)

if defined FOUND_ADB (
    for /f "usebackq delims=" %%i in (`powershell -NoProfile -ExecutionPolicy Bypass -Command "$p = (Get-Item (Split-Path -Parent '%FOUND_ADB%')).Parent.FullName; Write-Output $p"`) do (
        set "FOUND_SDK=%%i"
    )
    echo   [+] НАЙДЕН ANDROID SDK НА ДИСКЕ E:
    echo       Каталог SDK: !FOUND_SDK!
    echo       Утилита adb: !FOUND_ADB!
) else (
    rem Если на E: adb не найден, проверим C: и стандартные пути
    if exist "%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe" (
        set "FOUND_SDK=%LOCALAPPDATA%\Android\Sdk"
        set "FOUND_ADB=%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe"
        echo   [+] Найден SDK в стандартной папке: !FOUND_SDK!
    ) else (
        echo   [-] Файл adb.exe на диске E: не обнаружен.
        echo       Поиск в корневых папках E:\Android, E:\AndroidStudio, E:\Epic Games, E:\NVPACK...
        for /f "usebackq delims=" %%i in (`powershell -NoProfile -ExecutionPolicy Bypass -Command "$d = Get-ChildItem -Path 'E:\' -Directory -ErrorAction SilentlyContinue | Where-Object { $_.Name -match 'android|sdk|studio|nvpack|epic' }; foreach ($item in $d) { $f = Get-ChildItem -Path $item.FullName -Filter 'adb.exe' -Recurse -Depth 4 -ErrorAction SilentlyContinue | Select-Object -First 1; if ($f) { Write-Output $f.FullName; break } }"`) do (
            set "FOUND_ADB=%%i"
        )
        if defined FOUND_ADB (
            for /f "usebackq delims=" %%i in (`powershell -NoProfile -ExecutionPolicy Bypass -Command "$p = (Get-Item (Split-Path -Parent '%FOUND_ADB%')).Parent.FullName; Write-Output $p"`) do (
                set "FOUND_SDK=%%i"
            )
            echo   [+] НАЙДЕН SDK: !FOUND_SDK!
        )
    )
)

echo.

rem 2. Поиск NDK на диске E:
echo Проверка NDK (Native Development Kit для C++/UE5)...
for /f "usebackq delims=" %%i in (`powershell -NoProfile -ExecutionPolicy Bypass -Command "$f = Get-ChildItem -Path 'E:\' -Filter 'ndk-build.cmd' -Recurse -Depth 6 -ErrorAction SilentlyContinue | Select-Object -First 1; if ($f) { Write-Output (Split-Path -Parent $f.FullName) }"`) do (
    set "FOUND_NDK=%%i"
)
if defined FOUND_NDK (
    echo   [+] НАЙДЕН NDK: !FOUND_NDK!
) else (
    if defined FOUND_SDK (
        if exist "!FOUND_SDK!\ndk" (
            for /f "tokens=*" %%n in ('dir /b /ad "!FOUND_SDK!\ndk" 2^>nul') do (
                set "FOUND_NDK=!FOUND_SDK!\ndk\%%n"
                echo   [+] НАЙДЕН NDK в SDK: !FOUND_NDK!
            )
        )
    )
)

echo.

rem 3. Поиск Java / JDK на диске E:
echo Поиск Java / JDK на диске E: (jbr от студии или OpenJDK от UE5)...
for /f "usebackq delims=" %%i in (`powershell -NoProfile -ExecutionPolicy Bypass -Command "$j = Get-ChildItem -Path 'E:\' -Filter 'javac.exe' -Recurse -Depth 6 -ErrorAction SilentlyContinue | Select-Object -First 1; if ($j) { Write-Output (Split-Path -Parent (Split-Path -Parent $j.FullName)) } else { $j2 = Get-ChildItem -Path 'E:\' -Filter 'java.exe' -Recurse -Depth 6 -ErrorAction SilentlyContinue | Where-Object { $_.FullName -match 'jbr|jdk|jre' } | Select-Object -First 1; if ($j2) { Write-Output (Split-Path -Parent (Split-Path -Parent $j2.FullName)) } }"`) do (
    set "FOUND_JDK=%%i"
)
if defined FOUND_JDK (
    echo   [+] НАЙДЕН JDK / JRE: !FOUND_JDK!
) else (
    if defined JAVA_HOME (
        echo   [+] Используется системный JAVA_HOME: %JAVA_HOME%
        set "FOUND_JDK=%JAVA_HOME%"
    ) else (
        echo   [-] Отдельный JDK на диске E: не найден (будет использован системный, если есть).
    )
)

echo.
echo ======================================================================
echo                    ДЕТАЛИЗАЦИЯ НАЙДЕННОГО SDK
echo ======================================================================

if defined FOUND_SDK (
    if exist "!FOUND_SDK!\build-tools" (
        echo   Установленные Build-Tools:
        for /f "tokens=*" %%b in ('dir /b /ad "!FOUND_SDK!\build-tools" 2^>nul') do (
            echo     - %%b
        )
    )
    if exist "!FOUND_SDK!\platforms" (
        echo   Установленные Android Platforms (API):
        for /f "tokens=*" %%p in ('dir /b /ad "!FOUND_SDK!\platforms" 2^>nul') do (
            echo     - %%p
        )
    )
    if defined FOUND_ADB (
        echo   Версия ADB:
        for /f "tokens=*" %%v in ('"!FOUND_ADB!" version 2^>nul') do (
            echo     %%v
        )
    )
) else (
    echo [!] SDK не был найден автоматически.
    echo Если ты помнишь примерную папку на E:, укажи её вручную.
)

echo.
echo ======================================================================
echo                       ДЕЙСТВИЕ ПО НАСТРОЙКЕ
echo ======================================================================

if not defined FOUND_SDK (
    echo Не удалось найти рабочую папку SDK на диске E:.
    echo Проверь, как называлась папка, или запусти полный поиск find_vscode_android.bat
    echo.
    pause
    exit /b 1
)

echo Хочешь подключить этот SDK в Windows (настроить ANDROID_HOME и добавить adb в PATH)?
echo После этого:
echo   1. Команда adb будет работать в любой консоли и терминале VS Code.
echo   2. VS Code и Gradle смогут собирать APK без переустановки Android Studio.
echo.
set /p CONFIRM="Применить настройки окружения в Windows? (Y/N): "

if /i "%CONFIRM%" neq "Y" (
    echo Настройки не были изменены.
    echo Путь к SDK для ручной настройки: %FOUND_SDK%
    echo.
    pause
    exit /b 0
)

echo.
echo Применяем настройки окружения (setx)...

setx ANDROID_HOME "%FOUND_SDK%" >nul
setx ANDROID_SDK_ROOT "%FOUND_SDK%" >nul
echo   [OK] ANDROID_HOME     = %FOUND_SDK%
echo   [OK] ANDROID_SDK_ROOT = %FOUND_SDK%

if defined FOUND_NDK (
    setx ANDROID_NDK_HOME "%FOUND_NDK%" >nul
    setx NDK_ROOT "%FOUND_NDK%" >nul
    echo   [OK] ANDROID_NDK_HOME = %FOUND_NDK%
)

if defined FOUND_JDK (
    setx JAVA_HOME "%FOUND_JDK%" >nul
    echo   [OK] JAVA_HOME        = %FOUND_JDK%
)

rem Добавление platform-tools в User PATH (без порчи существующего PATH)
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
    "$sdkP = '%FOUND_SDK%\platform-tools';" ^
    "$oldP = [Environment]::GetEnvironmentVariable('Path', 'User');" ^
    "if ($oldP -notmatch [regex]::Escape($sdkP)) { [Environment]::SetEnvironmentVariable('Path', ($oldP + ';' + $sdkP), 'User'); Write-Host '  [OK] Папка platform-tools добавлена в User PATH' } else { Write-Host '  [OK] platform-tools уже была в User PATH' }"

echo.
echo ======================================================================
echo                          ВСЁ ГОТОВО!
echo ======================================================================
echo SDK успешно зарегистрирован в Windows!
echo.
echo Что теперь можно делать:
echo  1. Открой НОВОЕ окно командной строки (cmd) или PowerShell.
echo  2. Напиши "adb devices" - команда сразу сработает!
echo  3. Ты можешь собирать Android проекты прямо в VS Code или через Gradle,
echo     не тратя время на повторную установку Android Studio.
echo ======================================================================
echo.
pause
