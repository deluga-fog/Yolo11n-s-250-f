@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

title Настройка горячей клавиши удаления в X-AnyLabeling

set "RC_FILE=%USERPROFILE%\.xanylabelingrc"

echo ======================================================================
echo       НАСТРОЙКА ГОРЯЧЕЙ КЛАВИШИ УДАЛЕНИЯ ФОТО В X-ANYLABELING
echo ======================================================================
echo.
echo Сейчас для удаления фото приходится жать: Fn + Ctrl + Shift + Delete
echo Мы заменим это на одну удобную кнопку!
echo.
echo ВНИМАНИЕ:
echo В программе есть два действия удаления:
echo   1. Удалить всё фото целиком
echo   2. Удалить одну выделенную рамку (бокс)
echo.
echo ======================================================================
echo ВЫБЕРИ УДОБНЫЙ ВАРИАНТ:
echo ======================================================================
echo   [1] Удаление фото на "Delete", а удаление рамок на "Backspace"
echo   [2] Удаление фото на "Backspace", а удаление рамок на "Delete" (Рекомендуется!)
echo   [3] Удаление фото на букву "D", а удаление рамок на "Delete"
echo ======================================================================
set /p CHOICE="Твой выбор (1, 2 или 3, по умолчанию 2): "

if "%CHOICE%"=="1" (
    set "IMG_KEY=Delete"
    set "POLY_KEY=Backspace"
) else if "%CHOICE%"=="3" (
    set "IMG_KEY=D"
    set "POLY_KEY=Delete"
) else (
    set "IMG_KEY=Backspace"
    set "POLY_KEY=Delete"
)

echo.
echo Закрой X-AnyLabeling перед применением настроек (если она открыта)!
echo Применяем настройки для файла: %RC_FILE%
echo.

powershell -NoProfile -ExecutionPolicy Bypass -Command ^
    "$path = [System.IO.Path]::Combine($env:USERPROFILE, '.xanylabelingrc');" ^
    "$imgKey = '%IMG_KEY%';" ^
    "$polyKey = '%POLY_KEY%';" ^
    "if (Test-Path $path) {" ^
    "    $content = Get-Content -Path $path -Raw -Encoding UTF8;" ^
    "    if ($content -match 'delete_image_file:') {" ^
    "        $content = $content -replace 'delete_image_file:\s*.*', ('delete_image_file: ' + $imgKey);" ^
    "    } else {" ^
    "        $content += [Environment]::NewLine + 'shortcuts:' + [Environment]::NewLine + '  delete_image_file: ' + $imgKey;" ^
    "    }" ^
    "    if ($content -match 'delete_polygon:') {" ^
    "        $content = $content -replace 'delete_polygon:\s*.*', ('delete_polygon: ' + $polyKey);" ^
    "    }" ^
    "    Set-Content -Path $path -Value $content -Encoding UTF8;" ^
    "    Write-Host '  [OK] Конфиг успешно обновлен!';" ^
    "} else {" ^
    "    $newContent = 'shortcuts:' + [Environment]::NewLine + '  delete_image_file: ' + $imgKey + [Environment]::NewLine + '  delete_polygon: ' + $polyKey;" ^
    "    Set-Content -Path $path -Value $newContent -Encoding UTF8;" ^
    "    Write-Host '  [OK] Создан новый файл настроек .xanylabelingrc!';" ^
    "}"

echo.
echo ======================================================================
echo Готово! Теперь:
echo   - Удалить текущее фото: клавиша [%IMG_KEY%]
echo   - Удалить рамку:        клавиша [%POLY_KEY%]
echo.
echo Запусти X-AnyLabeling и проверяй!
echo ======================================================================
pause
