@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

echo ========================================
echo Flet应用程序打包脚本
echo ========================================

REM 检查Python环境
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到Python环境
    pause
    exit /b 1
)

echo 发现Python环境: 
python --version

REM 显示选项
echo.
echo 请选择打包方式:
echo 1. PyInstaller (推荐)
echo 2. Nuitka
echo 3. PyInstaller (单文件模式)
echo 4. Nuitka (单文件模式)
echo 5. 清理构建文件
echo 0. 退出
echo.

set /p choice=请输入选项 (0-5): 

REM 处理用户选择
if "%choice%"=="0" (
    echo 退出打包程序
    exit /b 0
)

if "%choice%"=="1" (
    echo 使用PyInstaller打包...
    python -m PyInstaller flet_app.spec
    if !errorlevel! equ 0 (
        echo.
        echo 打包完成! 可执行文件位于 dist\津工电子上位机监控系统.exe
    ) else (
        echo.
        echo PyInstaller打包失败!
    )
    goto end
)

if "%choice%"=="2" (
    echo 使用Nuitka打包...
    python build_nuitka.py
    if !errorlevel! equ 0 (
        echo.
        echo 打包完成! 可执行文件位于 dist\main.exe
    ) else (
        echo.
        echo Nuitka打包失败!
    )
    goto end
)

if "%choice%"=="3" (
    echo 使用PyInstaller单文件模式打包...
    python -m PyInstaller --onefile --noconsole --name "津工电子上位机监控系统" main.py
    if !errorlevel! equ 0 (
        echo.
        echo 打包完成! 可执行文件位于 dist\津工电子上位机监控系统.exe
    ) else (
        echo.
        echo PyInstaller单文件打包失败!
    )
    goto end
)

if "%choice%"=="4" (
    echo 使用Nuitka单文件模式打包...
    python build_nuitka.py
    if !errorlevel! equ 0 (
        echo.
        echo 打包完成! 可执行文件位于 dist\main.exe
    ) else (
        echo.
        echo Nuitka单文件打包失败!
    )
    goto end
)

if "%choice%"=="5" (
    echo 清理构建文件...
    if exist build rmdir /s /q build
    if exist dist rmdir /s /q dist
    if exist flet_app.spec del flet_app.spec
    echo 清理完成
    goto end
)

echo 无效选项: %choice%
goto end

:end
echo.
echo 按任意键退出...
pause >nul