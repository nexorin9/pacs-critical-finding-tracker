"""
批量处理模式 - 接收包含多个报告JSON文件的目录，批量分析后输出汇总报告
"""

import json
import logging
import sys
from pathlib import Path
from typing import List, Dict, Tuple
from datetime import datetime

from adapters import load_data
from nlp.critical_finder import find_critical_findings
from rules.time_window import align_and_classify
from rules.escalation import infer_escalations


logger = logging.getLogger(__name__)


def find_json_files(directory: str) -> List[Path]:
    """
    递归查找目录下所有 JSON 文件

    Args:
        directory: 目录路径

    Returns:
        JSON 文件路径列表
    """
    dir_path = Path(directory)
    json_files = []

    if not dir_path.exists() or not dir_path.is_dir():
        logger.error(f"目录不存在或不是有效目录: {directory}")
        return []

    for item in dir_path.rglob("*.json"):
        # 排除明显是输出文件的路径
        if "output" not in str(item) and "escalation" not in str(item):
            json_files.append(item)

    return sorted(json_files)


def process_single_file(
    report_path: str,
    threshold_minutes: int = 30
) -> Tuple[int, int, int, List[Dict]]:
    """
    处理单个报告文件

    Returns:
        (total_reports, critical_count, escalation_count, escalations)
    """
    reports = load_json(report_path)

    # 查找对应的处理记录
    report_file = Path(report_path)
    processings_path = report_file.parent / "sample_processings.json"

    if processings_path.exists():
        processings = load_json(str(processings_path))
    else:
        processings = []
        logger.warning(f"处理记录文件不存在: {processings_path}，将仅分析报告中的危急标识")

    # NLP 危急表述抽取
    reports_with_critical = find_critical_findings(reports)
    critical_count = sum(1 for r in reports_with_critical if r.get('is_critical'))

    # 时间窗口对齐 + 状态分类
    aligned = align_and_classify(reports_with_critical, processings, threshold_minutes=threshold_minutes)

    # 漏传推断
    escalations = infer_escalations(reports_with_critical, aligned)
    escalation_count = len(escalations)

    return len(reports), critical_count, escalation_count, escalations


def load_json(filepath: str) -> List[Dict]:
    """加载 JSON 文件"""
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)


def batch_process(
    directory: str,
    output_file: str = None,
    threshold_minutes: int = 30,
    verbose: bool = False
) -> Dict:
    """
    批量处理目录下所有报告文件

    Args:
        directory: 包含报告JSON文件的目录
        output_file: 汇总输出文件路径
        threshold_minutes: 超时阈值
        verbose: 是否打印详细信息

    Returns:
        汇总结果字典
    """
    logger.info(f"开始批量处理: {directory}")
    print(f"[批量处理] 扫描目录: {directory}")

    json_files = find_json_files(directory)

    if not json_files:
        logger.error(f"未找到任何报告JSON文件: {directory}")
        print(f"[错误] 未找到任何报告JSON文件")
        return {
            "total_files": 0,
            "total_reports": 0,
            "total_critical": 0,
            "total_escalations": 0,
            "files": []
        }

    logger.info(f"发现 {len(json_files)} 个报告文件")
    print(f"[批量处理] 发现 {len(json_files)} 个报告文件")

    results = []
    total_reports = 0
    total_critical = 0
    total_escalations = 0

    for i, file_path in enumerate(json_files, 1):
        if verbose:
            print(f"[{i}/{len(json_files)}] 处理中: {file_path.name}")

        try:
            t, c, e, escalations = process_single_file(str(file_path), threshold_minutes)
            total_reports += t
            total_critical += c
            total_escalations += e

            results.append({
                "file": str(file_path),
                "file_name": file_path.name,
                "total_reports": t,
                "critical_count": c,
                "escalation_count": e,
                "escalations": escalations
            })

            if verbose:
                print(f"  → 报告: {t}, 危急: {c}, 漏传: {e}")

        except Exception as ex:
            logger.error(f"处理文件失败 {file_path}: {ex}")
            print(f"  → 错误: {ex}")
            results.append({
                "file": str(file_path),
                "file_name": file_path.name,
                "error": str(ex)
            })

    summary = {
        "total_files": len(json_files),
        "total_reports": total_reports,
        "total_critical": total_critical,
        "total_escalations": total_escalations,
        "timestamp": datetime.now().isoformat(),
        "threshold_minutes": threshold_minutes,
        "files": results
    }

    # 输出汇总报告
    print(f"\n{'='*60}")
    print(f"  批量处理汇总报告")
    print(f"{'='*60}")
    print(f"  处理文件数:   {total_reports}")
    print(f"  总报告数:     {total_reports}")
    print(f"  危急报告数:   {total_critical}")
    print(f"  漏传总数:     {total_escalations}")
    print(f"{'='*60}\n")

    # 保存结果
    if output_file:
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # 转换 escalations 为可序列化格式
        serializable_summary = _make_serializable(summary)

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(serializable_summary, f, ensure_ascii=False, indent=2)

        logger.info(f"汇总报告已保存: {output_path}")
        print(f"[OK] 汇总报告已保存: {output_path}")

    return summary


def _make_serializable(obj):
    """递归转换对象为可序列化格式"""
    if isinstance(obj, dict):
        return {k: _make_serializable(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [_make_serializable(item) for item in obj]
    elif hasattr(obj, 'to_dict'):
        return obj.to_dict()
    elif hasattr(obj, '__dict__'):
        return obj.__dict__
    else:
        return obj


if __name__ == "__main__":
    # 测试批量处理
    import sys
    if len(sys.argv) > 1:
        directory = sys.argv[1]
        batch_process(directory, verbose=True)
    else:
        print("用法: python batch_processor.py <目录路径>")