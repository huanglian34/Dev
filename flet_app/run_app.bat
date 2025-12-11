@echo off
:: Flet应用程序启动脚本
:: 自动检查和安装依赖，然后运行主程序

echo 正在启动津工电子上位机监控系统...
echo ========================================

:: 切换到脚本所在目录
cd /d "%~dp0"

:: 运行Python脚本
python run_app.py

:: 检查运行结果
if %errorlevel% equ 0 (
    echo.
    echo 应用程序已正常退出。
) else (
    echo.
    echo 应用程序运行出错，请检查以上输出信息。
)

echo.
echo 按任意键退出...
pause >nul