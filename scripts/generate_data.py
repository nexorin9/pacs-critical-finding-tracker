#!/usr/bin/env python
"""
数据生成器调用脚本
用于 scripts/run.sh / run.bat 中调用 Python 数据生成器
"""

import sys
from pathlib import Path

# 将项目根目录加入路径
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.adapters.data_generator import generate_all_data


def main():
    """调用统一数据生成入口"""
    print("=" * 50)
    print("PACS 危急值追踪系统 - 数据生成")
    print("=" * 50)

    # 生成 200 条模拟数据
    reports_path, processings_path = generate_all_data(
        output_dir=None,  # 默认输出到 data/
        report_count=200
    )

    print("\n" + "=" * 50)
    print("数据生成完成!")
    print(f"报告文件: {reports_path}")
    print(f"处理记录文件: {processings_path}")
    print("=" * 50)

    return 0


if __name__ == "__main__":
    sys.exit(main())