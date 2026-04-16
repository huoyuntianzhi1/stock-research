@echo off
chcp 65001 >nul
title 股票背调信息搜集 - 启动器
echo.
echo  ╔══════════════════════════════════════╗
echo  ║     股票背调信息搜集 - Apple 风格版    ║
echo  ╚══════════════════════════════════════╝
echo.

REM ── 检查 Python ──
where python >nul 2>nul
if %errorlevel% neq 0 (
    echo  [错误] 未检测到 Python，请先安装 Python 3.10+
    echo  下载地址: https://www.python.org/downloads/
    echo.
    pause
    exit /b 1
)

REM ── 显示 Python 版本 ──
for /f "tokens=*" %%v in ('python --version 2^>^&1') do echo  Python 版本: %%v
echo.

REM ── 检查虚拟环境 ──
if not exist "venv\Scripts\activate.bat" (
    echo  [1/3] 首次运行，正在创建虚拟环境...
    python -m venv venv
    if %errorlevel% neq 0 (
        echo  [错误] 创建虚拟环境失败
        pause
        exit /b 1
    )
    echo  [1/3] 虚拟环境创建完成
) else (
    echo  [1/3] 虚拟环境已存在，跳过创建
)

REM ── 激活虚拟环境 ──
call venv\Scripts\activate.bat

REM ── 安装依赖 ──
echo  [2/3] 正在检查并安装依赖...
pip install -r requirements.txt -q
if %errorlevel% neq 0 (
    echo  [错误] 依赖安装失败，请检查网络连接
    pause
    exit /b 1
)
echo  [2/3] 依赖安装完成

REM ── 启动应用 ──
echo  [3/3] 正在启动应用...
echo.
echo  浏览器将自动打开 http://localhost:8501
echo  按 Ctrl+C 可停止应用
echo.
echo  ─────────────────────────────────────
echo.

streamlit run app.py --server.headless true --server.port 8501

pause
