@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

title Поиск VS Code и Android окружения на ПК

set "REPORT=%~dp0vscode_android_search_report.txt"
if exist "%REPORT%" del /f /q "%REPORT%" 2>nul

echo ======================================================================
echo    ПОИСК VS CODE И ANDROID-ОКРУЖЕНИЯ НА ПК
echo    Дата: %DATE%  Время: %TIME%
echo ======================================================================
echo.

(
echo ======================================================================
echo    ОТЧЕТ ПОИСКА VS CODE И ANDROID-ОКРУЖЕНИЯ
echo    Дата: %DATE%  Время: %TIME%
echo    Пользователь: %USERNAME%
echo    Компьютер:    %COMPUTERNAME%
echo ======================================================================
echo.
) > "%REPORT%"

set "FOUND_VSCODE="
set "FOUND_SDK="
set "FOUND_JAVA="
set "FOUND_GRADLE="
set "FOUND_AS="

rem ======================================================================
rem 1. ПРОВЕРКА VISUAL STUDIO CODE
rem ======================================================================
echo [1/6] Поиск Visual Studio Code...
(
echo ----------------------------------------------------------------------
echo [1] VISUAL STUDIO CODE
echo ----------------------------------------------------------------------
) >> "%REPORT%"

for /f "tokens=*" %%i in ('where code.cmd 2^>nul') do (
    set "FOUND_VSCODE=%%i"
    echo   [+] В PATH найден code.cmd: %%i
    echo   [+] В PATH найден code.cmd: %%i >> "%REPORT%"
)
for /f "tokens=*" %%i in ('where code.exe 2^>nul') do (
    if not defined FOUND_VSCODE set "FOUND_VSCODE=%%i"
    echo   [+] В PATH найден Code.exe: %%i
    echo   [+] В PATH найден Code.exe: %%i >> "%REPORT%"
)

if exist "%LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe" (
    if not defined FOUND_VSCODE set "FOUND_VSCODE=%LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe"
    echo   [+] Найден User Install: %LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe
    echo   [+] Найден User Install: %LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe >> "%REPORT%"
)
if exist "%ProgramFiles%\Microsoft VS Code\Code.exe" (
    if not defined FOUND_VSCODE set "FOUND_VSCODE=%ProgramFiles%\Microsoft VS Code\Code.exe"
    echo   [+] Найден System Install (64-bit): %ProgramFiles%\Microsoft VS Code\Code.exe
    echo   [+] Найден System Install (64-bit): %ProgramFiles%\Microsoft VS Code\Code.exe >> "%REPORT%"
)
if exist "%ProgramFiles(x86)%\Microsoft VS Code\Code.exe" (
    if not defined FOUND_VSCODE set "FOUND_VSCODE=%ProgramFiles(x86)%\Microsoft VS Code\Code.exe"
    echo   [+] Найден System Install (32-bit): %ProgramFiles(x86)%\Microsoft VS Code\Code.exe
    echo   [+] Найден System Install (32-bit): %ProgramFiles(x86)%\Microsoft VS Code\Code.exe >> "%REPORT%"
)
if exist "C:\VSCode\Code.exe" (
    if not defined FOUND_VSCODE set "FOUND_VSCODE=C:\VSCode\Code.exe"
    echo   [+] Найден: C:\VSCode\Code.exe
    echo   [+] Найден: C:\VSCode\Code.exe >> "%REPORT%"
)
if exist "D:\VSCode\Code.exe" (
    if not defined FOUND_VSCODE set "FOUND_VSCODE=D:\VSCode\Code.exe"
    echo   [+] Найден: D:\VSCode\Code.exe
    echo   [+] Найден: D:\VSCode\Code.exe >> "%REPORT%"
)
if exist "E:\VSCode\Code.exe" (
    if not defined FOUND_VSCODE set "FOUND_VSCODE=E:\VSCode\Code.exe"
    echo   [+] Найден: E:\VSCode\Code.exe
    echo   [+] Найден: E:\VSCode\Code.exe >> "%REPORT%"
)

rem Проверка установленных расширений VS Code
echo.
echo     Проверка расширений VS Code (Android / Java / Kotlin / Flutter)...
(
echo.
echo   Расширения VS Code:
) >> "%REPORT%"

set "EXT_DIR=%USERPROFILE%\.vscode\extensions"
if exist "%EXT_DIR%" (
    echo   [+] Каталог расширений: %EXT_DIR%
    echo   [+] Каталог расширений: %EXT_DIR% >> "%REPORT%"
    powershell -NoProfile -ExecutionPolicy Bypass -Command "$exts = Get-ChildItem -Path $env:USERPROFILE\.vscode\extensions -Directory -ErrorAction SilentlyContinue | Where-Object { $_.Name -match 'android|kotlin|java|flutter|dart|reactnative|gradle' }; if ($exts) { foreach ($e in $exts) { Write-Host ('      * ' + $e.Name); Add-Content -Path $env:REPORT -Value ('      * ' + $e.Name) } } else { Write-Host '      (Расширения Android/Java/Kotlin пока не установлены)'; Add-Content -Path $env:REPORT -Value '      (Расширения Android/Java/Kotlin пока не установлены)' }"
) else (
    echo   [-] Каталог расширений %EXT_DIR% не найден.
    echo   [-] Каталог расширений %EXT_DIR% не найден. >> "%REPORT%"
)

rem Проверка настроек VS Code
if exist "%APPDATA%\Code\User\settings.json" (
    echo   [+] Файл настроек: %APPDATA%\Code\User\settings.json
    echo   [+] Файл настроек: %APPDATA%\Code\User\settings.json >> "%REPORT%"
    powershell -NoProfile -ExecutionPolicy Bypass -Command "$s = Get-Content -Raw $env:APPDATA\Code\User\settings.json -ErrorAction SilentlyContinue; if ($s -match '(java\.home|android|sdk|gradle)') { Write-Host '      [!] В settings.json настроены параметры Java/Android/SDK'; Add-Content -Path $env:REPORT -Value '      [!] В settings.json настроены параметры Java/Android/SDK' }"
)

echo.

rem ======================================================================
rem 2. ПРОВЕРКА ANDROID SDK И ИНСТРУМЕНТОВ
rem ======================================================================
echo [2/6] Поиск Android SDK и инструментов (adb, build-tools, platforms)...
(
echo.
echo ----------------------------------------------------------------------
echo [2] ANDROID SDK И ИНСТРУМЕНТЫ
echo ----------------------------------------------------------------------
) >> "%REPORT%"

if defined ANDROID_HOME (
    echo   [+] Переменная ANDROID_HOME = %ANDROID_HOME%
    echo   [+] Переменная ANDROID_HOME = %ANDROID_HOME% >> "%REPORT%"
    set "FOUND_SDK=%ANDROID_HOME%"
)
if defined ANDROID_SDK_ROOT (
    echo   [+] Переменная ANDROID_SDK_ROOT = %ANDROID_SDK_ROOT%
    echo   [+] Переменная ANDROID_SDK_ROOT = %ANDROID_SDK_ROOT% >> "%REPORT%"
    if not defined FOUND_SDK set "FOUND_SDK=%ANDROID_SDK_ROOT%"
)

rem Проверка стандартных мест размещения Android SDK
if exist "%LOCALAPPDATA%\Android\Sdk\platform-tools" (
    if not defined FOUND_SDK set "FOUND_SDK=%LOCALAPPDATA%\Android\Sdk"
    echo   [+] Найден стандартный каталог: %LOCALAPPDATA%\Android\Sdk
    echo   [+] Найден стандартный каталог: %LOCALAPPDATA%\Android\Sdk >> "%REPORT%"
)
if exist "C:\Android\Sdk\platform-tools" (
    if not defined FOUND_SDK set "FOUND_SDK=C:\Android\Sdk"
    echo   [+] Найден SDK: C:\Android\Sdk
    echo   [+] Найден SDK: C:\Android\Sdk >> "%REPORT%"
)
if exist "D:\Android\Sdk\platform-tools" (
    if not defined FOUND_SDK set "FOUND_SDK=D:\Android\Sdk"
    echo   [+] Найден SDK: D:\Android\Sdk
    echo   [+] Найден SDK: D:\Android\Sdk >> "%REPORT%"
)
if exist "E:\Android\Sdk\platform-tools" (
    if not defined FOUND_SDK set "FOUND_SDK=E:\Android\Sdk"
    echo   [+] Найден SDK: E:\Android\Sdk
    echo   [+] Найден SDK: E:\Android\Sdk >> "%REPORT%"
)
if exist "C:\Android\android-sdk\platform-tools" (
    if not defined FOUND_SDK set "FOUND_SDK=C:\Android\android-sdk"
    echo   [+] Найден SDK: C:\Android\android-sdk
    echo   [+] Найден SDK: C:\Android\android-sdk >> "%REPORT%"
)
if exist "D:\Android\android-sdk\platform-tools" (
    if not defined FOUND_SDK set "FOUND_SDK=D:\Android\android-sdk"
    echo   [+] Найден SDK: D:\Android\android-sdk
    echo   [+] Найден SDK: D:\Android\android-sdk >> "%REPORT%"
)
if exist "E:\Android\android-sdk\platform-tools" (
    if not defined FOUND_SDK set "FOUND_SDK=E:\Android\android-sdk"
    echo   [+] Найден SDK: E:\Android\android-sdk
    echo   [+] Найден SDK: E:\Android\android-sdk >> "%REPORT%"
)

for /f "tokens=*" %%i in ('where adb.exe 2^>nul') do (
    echo   [+] adb.exe в PATH: %%i
    echo   [+] adb.exe в PATH: %%i >> "%REPORT%"
)

if not defined FOUND_SDK (
    echo   [*] Поиск остаточного Android SDK на диске E: (UE5 / Android Studio)...
    for /f "usebackq delims=" %%i in (`powershell -NoProfile -ExecutionPolicy Bypass -Command "$f = Get-ChildItem -Path 'E:\' -Filter 'adb.exe' -Recurse -Depth 6 -ErrorAction SilentlyContinue | Select-Object -First 1; if ($f) { Write-Output (Split-Path -Parent (Split-Path -Parent $f.FullName)) }"`) do (
        set "FOUND_SDK=%%i"
        echo   [+] НАЙДЕН ANDROID SDK НА ДИСКЕ E: %%i
        echo   [+] НАЙДЕН ANDROID SDK НА ДИСКЕ E: %%i >> "%REPORT%"
    )
)

if defined FOUND_SDK (
    echo.
    echo     Детализация Android SDK (%FOUND_SDK%):
    (
    echo.
    echo   Детализация Android SDK (%FOUND_SDK%^):
    ) >> "%REPORT%"

    if exist "%FOUND_SDK%\platform-tools\adb.exe" (
        echo   [+] adb.exe найден: %FOUND_SDK%\platform-tools\adb.exe
        echo   [+] adb.exe найден: %FOUND_SDK%\platform-tools\adb.exe >> "%REPORT%"
        for /f "tokens=*" %%v in ('"%FOUND_SDK%\platform-tools\adb.exe" version 2^>nul') do (
            echo         %%v
            echo         %%v >> "%REPORT%"
        )
    )

    if exist "%FOUND_SDK%\build-tools" (
        echo   [+] Установленные Build-Tools:
        echo   [+] Установленные Build-Tools: >> "%REPORT%"
        for /f "tokens=*" %%b in ('dir /b /ad "%FOUND_SDK%\build-tools" 2^>nul') do (
            echo         - %%b
            echo         - %%b >> "%REPORT%"
        )
    )

    if exist "%FOUND_SDK%\platforms" (
        echo   [+] Установленные Android Platforms (API):
        echo   [+] Установленные Android Platforms (API): >> "%REPORT%"
        for /f "tokens=*" %%p in ('dir /b /ad "%FOUND_SDK%\platforms" 2^>nul') do (
            echo         - %%p
            echo         - %%p >> "%REPORT%"
        )
    )

    if exist "%FOUND_SDK%\cmdline-tools" (
        echo   [+] Найден cmdline-tools
        echo   [+] Найден cmdline-tools >> "%REPORT%"
    )
    if exist "%FOUND_SDK%\ndk" (
        echo   [+] Найден NDK
        echo   [+] Найден NDK >> "%REPORT%"
        for /f "tokens=*" %%n in ('dir /b /ad "%FOUND_SDK%\ndk" 2^>nul') do (
            echo         - NDK: %%n
            echo         - NDK: %%n >> "%REPORT%"
        )
    )
) else (
    echo   [-] Android SDK не найден в стандартных путях.
    echo   [-] Android SDK не найден в стандартных путях. >> "%REPORT%"
)

echo.

rem ======================================================================
rem 3. ПРОВЕРКА JAVA И JDK
rem ======================================================================
echo [3/6] Поиск Java / JDK...
(
echo.
echo ----------------------------------------------------------------------
echo [3] JAVA И JDK
echo ----------------------------------------------------------------------
) >> "%REPORT%"

if defined JAVA_HOME (
    echo   [+] Переменная JAVA_HOME = %JAVA_HOME%
    echo   [+] Переменная JAVA_HOME = %JAVA_HOME% >> "%REPORT%"
    set "FOUND_JAVA=%JAVA_HOME%"
)

for /f "tokens=*" %%i in ('where javac.exe 2^>nul') do (
    if not defined FOUND_JAVA set "FOUND_JAVA=%%i"
    echo   [+] javac.exe (компилятор JDK) в PATH: %%i
    echo   [+] javac.exe (компилятор JDK) в PATH: %%i >> "%REPORT%"
)
for /f "tokens=*" %%i in ('where java.exe 2^>nul') do (
    echo   [+] java.exe в PATH: %%i
    echo   [+] java.exe в PATH: %%i >> "%REPORT%"
)

powershell -NoProfile -ExecutionPolicy Bypass -Command "$dirs = @('C:\Program Files\Java', 'C:\Program Files\Eclipse Adoptium', 'C:\Program Files\Zulu', 'C:\Program Files\Microsoft\jdk*', 'C:\Program Files\Amazon Corretto', 'C:\Program Files\Android\Android Studio\jbr', 'C:\Program Files\Android\Android Studio\jre', 'D:\Program Files\Java', 'E:\Program Files\Java'); foreach ($d in $dirs) { if (Test-Path $d) { $sub = Get-ChildItem -Path $d -ErrorAction SilentlyContinue; foreach ($s in $sub) { Write-Host ('   [+] Обнаружен JDK/JRE: ' + $s.FullName); Add-Content -Path $env:REPORT -Value ('   [+] Обнаружен JDK/JRE: ' + $s.FullName) } } }"

if not defined FOUND_JAVA (
    for /f "usebackq delims=" %%i in (`powershell -NoProfile -ExecutionPolicy Bypass -Command "$j = Get-ChildItem -Path 'E:\' -Filter 'javac.exe' -Recurse -Depth 6 -ErrorAction SilentlyContinue | Select-Object -First 1; if ($j) { Write-Output (Split-Path -Parent (Split-Path -Parent $j.FullName)) } else { $j2 = Get-ChildItem -Path 'E:\' -Filter 'java.exe' -Recurse -Depth 6 -ErrorAction SilentlyContinue | Where-Object { $_.FullName -match 'jbr|jdk|jre' } | Select-Object -First 1; if ($j2) { Write-Output (Split-Path -Parent (Split-Path -Parent $j2.FullName)) } }"`) do (
        set "FOUND_JAVA=%%i"
        echo   [+] НАЙДЕН JDK/JRE НА ДИСКЕ E: %%i
        echo   [+] НАЙДЕН JDK/JRE НА ДИСКЕ E: %%i >> "%REPORT%"
    )
)

for /f "tokens=*" %%v in ('java -version 2^>^&1') do (
    echo       %%v
    echo       %%v >> "%REPORT%"
)

echo.

rem ======================================================================
rem 4. ПРОВЕРКА GRADLE
rem ======================================================================
echo [4/6] Поиск Gradle...
(
echo.
echo ----------------------------------------------------------------------
echo [4] GRADLE
echo ----------------------------------------------------------------------
) >> "%REPORT%"

if defined GRADLE_HOME (
    echo   [+] Переменная GRADLE_HOME = %GRADLE_HOME%
    echo   [+] Переменная GRADLE_HOME = %GRADLE_HOME% >> "%REPORT%"
    set "FOUND_GRADLE=%GRADLE_HOME%"
)

for /f "tokens=*" %%i in ('where gradle.bat 2^>nul') do (
    set "FOUND_GRADLE=%%i"
    echo   [+] gradle.bat в PATH: %%i
    echo   [+] gradle.bat в PATH: %%i >> "%REPORT%"
)

if exist "%USERPROFILE%\.gradle\wrapper\dists" (
    echo   [+] Кэш версий Gradle wrapper (%USERPROFILE%\.gradle):
    echo   [+] Кэш версий Gradle wrapper (%USERPROFILE%\.gradle): >> "%REPORT%"
    for /f "tokens=*" %%g in ('dir /b /ad "%USERPROFILE%\.gradle\wrapper\dists" 2^>nul') do (
        echo         - %%g
        echo         - %%g >> "%REPORT%"
    )
    if not defined FOUND_GRADLE set "FOUND_GRADLE=%USERPROFILE%\.gradle"
)

if not defined FOUND_GRADLE (
    echo   [-] Gradle не найден в PATH.
    echo   [-] Gradle не найден в PATH. >> "%REPORT%"
)

echo.

rem ======================================================================
rem 5. ПРОВЕРКА ANDROID STUDIO И ЭМУЛЯТОРОВ (AVD)
rem ======================================================================
echo [5/6] Поиск Android Studio и эмуляторов...
(
echo.
echo ----------------------------------------------------------------------
echo [5] ANDROID STUDIO И ЭМУЛЯТОРЫ (AVD)
echo ----------------------------------------------------------------------
) >> "%REPORT%"

if exist "%ProgramFiles%\Android\Android Studio\bin\studio64.exe" (
    set "FOUND_AS=%ProgramFiles%\Android\Android Studio"
    echo   [+] Найдена Android Studio: %ProgramFiles%\Android\Android Studio
    echo   [+] Найдена Android Studio: %ProgramFiles%\Android\Android Studio >> "%REPORT%"
)
if exist "%LOCALAPPDATA%\Programs\Android Studio\bin\studio64.exe" (
    set "FOUND_AS=%LOCALAPPDATA%\Programs\Android Studio"
    echo   [+] Найдена Android Studio: %LOCALAPPDATA%\Programs\Android Studio
    echo   [+] Найдена Android Studio: %LOCALAPPDATA%\Programs\Android Studio >> "%REPORT%"
)
if exist "D:\Android\Android Studio\bin\studio64.exe" (
    set "FOUND_AS=D:\Android\Android Studio"
    echo   [+] Найдена Android Studio: D:\Android\Android Studio
    echo   [+] Найдена Android Studio: D:\Android\Android Studio >> "%REPORT%"
)
if exist "E:\Android\Android Studio\bin\studio64.exe" (
    set "FOUND_AS=E:\Android\Android Studio"
    echo   [+] Найдена Android Studio: E:\Android\Android Studio
    echo   [+] Найдена Android Studio: E:\Android\Android Studio >> "%REPORT%"
)

if exist "%USERPROFILE%\.android\avd" (
    echo   [+] Найдена папка виртуальных устройств (AVD):
    echo   [+] Найдена папка виртуальных устройств (AVD): >> "%REPORT%"
    for /f "tokens=*" %%a in ('dir /b "%USERPROFILE%\.android\avd\*.ini" 2^>nul') do (
        echo         - Эмулятор: %%~na
        echo         - Эмулятор: %%~na >> "%REPORT%"
    )
)

echo.

rem ======================================================================
rem 6. РЕЕСТР WINDOWS И СКАНИРОВАНИЕ ДИСКОВ C:, D:, E:
rem ======================================================================
echo [6/6] Поиск по реестру Windows и дискам (быстрый проход)...
(
echo.
echo ----------------------------------------------------------------------
echo [6] РЕЕСТР WINDOWS И ПОИСК НА ДИСКАХ
echo ----------------------------------------------------------------------
) >> "%REPORT%"

powershell -NoProfile -ExecutionPolicy Bypass -Command "$keys = @('HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*', 'HKLM:\Software\Wow6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*', 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*'); Get-ItemProperty $keys -ErrorAction SilentlyContinue | Where-Object { $_.DisplayName -match 'Visual Studio Code|Android|Studio|Java|JDK|SDK|Kotlin|Gradle' } | Select-Object DisplayName, DisplayVersion, InstallLocation | ForEach-Object { $line = ('   * ' + $_.DisplayName + ' [' + $_.DisplayVersion + '] -> ' + $_.InstallLocation); Write-Host $line; Add-Content -Path $env:REPORT -Value $line }"

rem Поиск adb.exe и Code.exe в корнях дисков C:, D:, E: (в типичных папках)
powershell -NoProfile -ExecutionPolicy Bypass -Command "$drives = Get-PSDrive -PSProvider FileSystem | Select-Object -ExpandProperty Root; foreach ($d in $drives) { $targets = @($d + 'Android', $d + 'Sdk', $d + 'tools', $d + 'dev', $d + 'yolo', $d + 'VSCode'); foreach ($t in $targets) { if (Test-Path $t) { $foundAdb = Get-ChildItem -Path $t -Filter 'adb.exe' -Recurse -Depth 3 -ErrorAction SilentlyContinue; if ($foundAdb) { foreach ($f in $foundAdb) { $m = ('   [+] Найден adb.exe: ' + $f.FullName); Write-Host $m; Add-Content -Path $env:REPORT -Value $m } }; $foundCode = Get-ChildItem -Path $t -Filter 'Code.exe' -Recurse -Depth 3 -ErrorAction SilentlyContinue; if ($foundCode) { foreach ($fc in $foundCode) { $m = ('   [+] Найден Code.exe: ' + $fc.FullName); Write-Host $m; Add-Content -Path $env:REPORT -Value $m } } } } }"

echo.
echo ======================================================================
echo                          ИТОГОВЫЙ СТАТУС
echo ======================================================================
(
echo.
echo ======================================================================
echo                          ИТОГОВЫЙ СТАТУС
echo ======================================================================
) >> "%REPORT%"

if defined FOUND_VSCODE (
    echo   VS Code:        УСТАНОВЛЕН (!FOUND_VSCODE!)
    echo   VS Code:        УСТАНОВЛЕН (!FOUND_VSCODE!) >> "%REPORT%"
) else (
    echo   VS Code:        НЕ НАЙДЕН
    echo   VS Code:        НЕ НАЙДЕН >> "%REPORT%"
)

if defined FOUND_SDK (
    echo   Android SDK:    УСТАНОВЛЕН (!FOUND_SDK!)
    echo   Android SDK:    УСТАНОВЛЕН (!FOUND_SDK!) >> "%REPORT%"
) else (
    echo   Android SDK:    НЕ НАЙДЕН
    echo   Android SDK:    НЕ НАЙДЕН >> "%REPORT%"
)

if defined FOUND_JAVA (
    echo   Java / JDK:     УСТАНОВЛЕН (!FOUND_JAVA!)
    echo   Java / JDK:     УСТАНОВЛЕН (!FOUND_JAVA!) >> "%REPORT%"
) else (
    echo   Java / JDK:     НЕ НАЙДЕН
    echo   Java / JDK:     НЕ НАЙДЕН >> "%REPORT%"
)

if defined FOUND_GRADLE (
    echo   Gradle:         УСТАНОВЛЕН (!FOUND_GRADLE!)
    echo   Gradle:         УСТАНОВЛЕН (!FOUND_GRADLE!) >> "%REPORT%"
) else (
    echo   Gradle:         НЕ НАЙДЕН
    echo   Gradle:         НЕ НАЙДЕН >> "%REPORT%"
)

if defined FOUND_AS (
    echo   Android Studio: УСТАНОВЛЕН (!FOUND_AS!)
    echo   Android Studio: УСТАНОВЛЕН (!FOUND_AS!) >> "%REPORT%"
)

echo.
echo ======================================================================
echo Полный отчет сохранен в:
echo %REPORT%
echo ======================================================================
echo.
pause
