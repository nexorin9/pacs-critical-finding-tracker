#!/bin/bash
#
# PACS 危急值追踪系统 - 数据流程集成脚本
# 一键运行：数据生成 → NLP分析 → 规则引擎 → TypeScript CLI报告 → 启动Web服务
#

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$SCRIPT_DIR"

echo "=========================================="
echo "PACS 危急值追踪系统 - 数据流程集成"
echo "=========================================="

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Step 1: 生成数据
echo -e "\n${YELLOW}[Step 1/5]${NC} 生成模拟数据..."
cd "$PROJECT_DIR"
export PYTHONPATH="$PROJECT_DIR"
python -c "
import sys
sys.path.insert(0, '.')
from src.adapters.data_generator import generate_all_data
generate_all_data()
"
if [ $? -ne 0 ]; then
    echo -e "${RED}[ERROR] 数据生成失败${NC}"
    exit 1
fi
echo -e "${GREEN}[OK] 数据生成完成${NC}"

# Step 2: NLP分析 + 规则引擎
echo -e "\n${YELLOW}[Step 2/5]${NC} 执行NLP分析 + 规则引擎..."
cd "$PROJECT_DIR"
REPORT_FILE="data/sample_reports.json"
PROCESSINGS_FILE="data/sample_processings.json"
OUTPUT_FILE="data/escalation_result.json"

python -c "
import sys
import json
sys.path.insert(0, '.')
from src.adapters import load_data
from src.nlp.critical_finder import find_critical_findings
from src.rules.time_window import align_and_classify
from src.rules.escalation import infer_escalations

reports = load_data()[0]
processings = load_data()[1]
reports_with_critical = find_critical_findings(reports)
aligned = align_and_classify(reports_with_critical, processings, threshold_minutes=30)
escalations = infer_escalations(reports_with_critical, aligned)

output_data = {
    'total_reports': len(reports),
    'critical_reports': sum(1 for r in reports_with_critical if r.get('is_critical')),
    'escalations': [e.to_dict() if hasattr(e, 'to_dict') else e for e in escalations],
    'threshold_minutes': 30,
}
with open('$OUTPUT_FILE', 'w', encoding='utf-8') as f:
    json.dump(output_data, f, ensure_ascii=False, indent=2)
print(f'Result saved to $OUTPUT_FILE')
"
if [ $? -ne 0 ]; then
    echo -e "${RED}[ERROR] NLP分析失败${NC}"
    exit 1
fi
echo -e "${GREEN}[OK] NLP分析完成${NC}"

# Step 3: TypeScript CLI 报告
echo -e "\n${YELLOW}[Step 3/5]${NC} 生成TypeScript CLI彩色报告..."
cd "$PROJECT_DIR"
npx ts-node src-ts/cli/index.ts report --input "$OUTPUT_FILE"
if [ $? -ne 0 ]; then
    echo -e "${RED}[ERROR] CLI报告生成失败${NC}"
    exit 1
fi
echo -e "${GREEN}[OK] CLI报告生成完成${NC}"

# Step 4: 启动Web服务
echo -e "\n${YELLOW}[Step 4/5]${NC} 启动Web可视化服务..."
cd "$PROJECT_DIR"
echo -e "${YELLOW}Web服务将在后台启动，访问 http://localhost:3000 查看可视化看板${NC}"
nohup npx ts-node src-ts/web/server.ts > logs/web_server.log 2>&1 &
WEB_PID=$!
echo $WEB_PID > logs/web_server.pid
echo -e "${GREEN}[OK] Web服务已启动 (PID: $WEB_PID)${NC}"

# Step 5: 输出统计摘要
echo -e "\n${YELLOW}[Step 5/5]${NC} 输出统计摘要..."
cd "$PROJECT_DIR"
npx ts-node src-ts/cli/index.ts stats --input "$OUTPUT_FILE"

echo -e "\n=========================================="
echo -e "${GREEN}数据流程执行完成！${NC}"
echo "=========================================="
echo -e "漏传清单JSON: ${OUTPUT_FILE}"
echo -e "Web服务 PID: ${WEB_PID}"
echo -e "查看日志: logs/web_server.log"
echo -e "停止Web服务: kill $WEB_PID"
echo "=========================================="