@echo off
echo ========================================
echo Reddit 商机解析智能体 - 快速启动
echo ========================================
echo.

REM 检查 Python 是否安装
py --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到 Python，请先安装 Python 3.8+
    pause
    exit /b 1
)

echo [1/3] 安装依赖...
py -m pip install -r requirements.txt
if errorlevel 1 (
    echo [错误] 依赖安装失败
    pause
    exit /b 1
)

echo.
echo [2/3] 检查配置文件...
if not exist .env (
    echo [警告] 未找到 .env 文件
    echo 请编辑 .env 文件，填入您的 OPENAI_API_KEY
    echo.
    pause
)

echo.
echo [3/3] 启动系统...
echo.
echo 请输入您的商业创意（例如：AI qwen in usa）
echo.
set /p IDEA="商业创意: "

if "%IDEA%"=="" (
    echo [错误] 商业创意不能为空
    pause
    exit /b 1
)

echo.
echo 正在验证: %IDEA%
echo.
py run_agent.py "%IDEA%"

pause
