"""
统一数据生成入口 - 生成模拟放射科报告 + HIS处理记录
支持从 YAML 配置文件读取参数
"""

import json
import os
from pathlib import Path
from typing import Tuple, List, Dict, Optional

import yaml

from .radiology_report import RadiologyReport, generate_reports, save_reports
from .his_processing import HisProcessing, generate_processings, save_processings


def load_config(config_path: str = None, use_example: bool = False) -> Dict:
    """
    从 YAML 配置文件加载参数

    Args:
        config_path: 配置文件路径，默认为 data/config.yaml
        use_example: 是否使用示例配置文件（data/example_config.yaml）

    Returns:
        配置字典
    """
    if config_path is None:
        config_path = Path(__file__).parent.parent.parent / "data" / "config.yaml"
    else:
        config_path = Path(config_path)

    # 如果指定使用示例配置，优先使用 example_config.yaml
    if use_example:
        example_path = Path(__file__).parent.parent.parent / "data" / "example_config.yaml"
        if example_path.exists():
            config_path = example_path

    if not config_path.exists():
        # 返回默认配置
        return {
            "data_generation": {
                "report_count": 200,
                "output_dir": "data"
            },
            "time_windows": {
                "high_risk_threshold": 30,
                "medium_risk_threshold": 15
            }
        }

    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)

    return config


def generate_all_data(output_dir: str = None, report_count: int = None, config_path: str = None,
                      use_example: bool = False) -> Tuple[str, str]:
    """
    生成全部模拟数据（报告 + 处理记录）

    Args:
        output_dir: 输出目录，优先级高于配置文件
        report_count: 报告数量，优先级高于配置文件
        config_path: 配置文件路径
        use_example: 是否使用示例配置文件（data/example_config.yaml）

    Returns:
        (reports_path, processings_path): 两个JSON文件的路径
    """
    # 加载配置
    config = load_config(config_path, use_example)

    # 获取参数（命令行参数优先于配置文件）
    if output_dir is None:
        output_dir = config.get("data_generation", {}).get("output_dir", "data")

    if report_count is None:
        report_count = config.get("data_generation", {}).get("report_count", 200)

    # 处理 output_dir 为相对路径的情况
    if not Path(output_dir).is_absolute():
        output_dir = Path(__file__).parent.parent.parent / output_dir
    else:
        output_dir = Path(output_dir)

    output_dir.mkdir(parents=True, exist_ok=True)

    reports_path = output_dir / "sample_reports.json"
    processings_path = output_dir / "sample_processings.json"

    print(f"正在生成 {report_count} 条模拟放射科报告...")

    # 获取各危急类型比例（如果有）
    critical_type_ratios = config.get("data_generation", {}).get("critical_type_ratios", {})

    # Step 1: 生成报告
    reports = generate_reports(report_count, critical_type_ratios=critical_type_ratios)
    save_reports(reports, str(reports_path))
    print(f"报告已保存: {reports_path}")

    # 统计危急报告数量
    critical_count = sum(1 for r in reports if r.is_critical)
    print(f"  - 总数: {len(reports)}, 危急报告: {critical_count}")

    # Step 2: 从报告生成HIS处理记录
    print(f"正在生成HIS处理记录...")
    processings = generate_processings(reports)
    save_processings(processings, str(processings_path))
    print(f"处理记录已保存: {processings_path}")
    print(f"  - 生成处理记录: {len(processings)} 条")

    return str(reports_path), str(processings_path)


def load_data(reports_path: str = None, processings_path: str = None) -> Tuple[List[Dict], List[Dict]]:
    """
    加载已生成的数据文件

    Returns:
        (reports, processings): 两个列表
    """
    if reports_path is None:
        reports_path = Path(__file__).parent.parent.parent / "data" / "sample_reports.json"
    if processings_path is None:
        processings_path = Path(__file__).parent.parent.parent / "data" / "sample_processings.json"

    with open(reports_path, 'r', encoding='utf-8') as f:
        reports = json.load(f)

    with open(processings_path, 'r', encoding='utf-8') as f:
        processings = json.load(f)

    return reports, processings


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="生成模拟放射科报告数据")
    parser.add_argument("--example", action="store_true", help="使用示例配置文件 (example_config.yaml)")
    parser.add_argument("--count", type=int, default=None, help="指定生成报告数量")
    args = parser.parse_args()

    # 直接运行：生成数据到 data/ 目录
    reports_path, processings_path = generate_all_data(
        report_count=args.count,
        use_example=args.example
    )
    print(f"\n数据生成完成!")
    print(f"报告文件: {reports_path}")
    print(f"处理记录文件: {processings_path}")