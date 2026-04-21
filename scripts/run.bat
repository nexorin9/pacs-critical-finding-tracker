@echo off
REM PACS 危急值追踪系统 - 数据流程集成脚本 (Windows)
REM 一键运行：数据生成 → NLP分析 → 规则引擎 → TypeScript CLI报告 → 启动Web服务

setlocal enabledelayedexpansion

echo ==========================================
echo PACS 危急值追踪系统 - 数据流程集成
echo ==========================================

set "SCRIPT_DIR=%~dp0"
set "PROJECT_DIR=%SCRIPT_DIR%.."

cd /d "%PROJECT_DIR%"

REM Step 1: 生成数据
echo.
echo [Step 1/5] 生成模拟数据...
cd /d "%PROJECT_DIR%"
python -m src.adapters.data_generator
if errorlevel 1 (
    echo [ERROR] 数据生成失败
    exit /b 1
)
echo [OK] 数据生成完成

REM Step 2: NLP分析 + 规则引擎
echo.
echo [Step 2/5] 执行NLP分析 + 规则引擎...
cd /d "%PROJECT_DIR%"
set "REPORT_FILE=data\sample_reports.json"
set "PROCESSINGS_FILE=data\sample_processings.json"
set "OUTPUT_FILE=data\escalation_result.json"

python -m src.main --input "%REPORT_FILE%" --processings "%PROCESSINGS_FILE%" --output "%OUTPUT_FILE%" --threshold 30
if errorlevel 1 (
    echo [ERROR] NLP分析失败
    exit /b 1
)
echo [OK] NLP分析完成

REM Step 3: TypeScript CLI 报告
echo.
echo [Step 3/5] 生成TypeScript CLI彩色报告...
cd /d "%PROJECT_DIR%"
npx ts-node src-ts\cli\index.ts report --input "%OUTPUT_FILE%"
if errorlevel 1 (
    echo [ERROR] CLI报告生成失败
    exit /b 1
)
echo [OK] CLI报告生成完成

REM Step 4: 启动Web服务
echo.
echo [Step 4/5] 启动Web可视化服务...
cd /d "%PROJECT_DIR%"
echo Web服务将在后台启动，访问 http://localhost:3000 查看可视化看板
start /b cmd /c "npx ts-node src-ts\web\server.ts > logs\web_server.log 2>&1"
echo [OK] Web服务已启动

REM Step 5: 输出统计摘要
echo.
echo [Step 5/5] 输出统计摘要...
cd /d "%PROJECT_DIR%"
npx ts-node src-ts\cli\index.ts stats --input "%OUTPUT_FILE%"

echo.
echo ==========================================
echo 数据流程执行完成！
echo ==========================================
echo 漏传清单JSON: %OUTPUT_FILE%
echo Web服务: http://localhost:3000
echo ==========================================

endlocal