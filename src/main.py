"""
PACS 危急值追踪系统 - Python CLI 入口
用法: python src/main.py --input data/sample_reports.json
"""

import argparse
import json
import logging
import sys
from pathlib import Path
from tqdm import tqdm

from adapters import load_data
from nlp.critical_finder import find_critical_findings
from rules.time_window import align_and_classify
from rules.escalation import infer_escalations
from reporter import generate_report
from batch_processor import batch_process
from watcher import start_watching
from cache import get_cache


def setup_logging(log_dir: str = "logs"):
    """配置日志记录"""
    log_path = Path(log_dir)
    log_path.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_path / "pacs_tracker.log", encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    return logging.getLogger(__name__)


def load_json(filepath: str):
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)


def main():
    logger = setup_logging()

    parser = argparse.ArgumentParser(
        description='PACS 危急值追踪系统 - 放射科影像危急值漏传检测',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
示例:
  # 单文件模式
  python src/main.py --input data/sample_reports.json
  python src/main.py --input data/sample_reports.json --processings data/sample_processings.json
  python src/main.py --input data/sample_reports.json --output escalation_report.json

  # 批量处理模式
  python src/main.py --batch data/reports/
  python src/main.py --batch data/reports/ --output batch_summary.json --verbose
        '''
    )
    parser.add_argument('--input', help='放射科报告JSON文件路径（单文件模式）')
    parser.add_argument('--processings', default=None, help='HIS处理记录JSON文件路径（默认与input同目录下sample_processings.json）')
    parser.add_argument('--output', default=None, help='输出JSON结果文件路径（可选）')
    parser.add_argument('--threshold', type=int, default=30, help='超时阈值（分钟，默认30）')
    parser.add_argument('--batch', default=None, help='批量处理模式：指定包含多个报告JSON文件的目录路径')
    parser.add_argument('--watch', default=None, help='流式处理模式：监听指定目录新出现的JSON文件，实时分析')
    parser.add_argument('--watch-output', default=None, help='流式处理结果输出目录（默认：watch目录下的output/）')
    parser.add_argument('--verbose', action='store_true', help='verbose模式：打印每个文件的处理进度')
    parser.add_argument('--no-cache', action='store_true', help='禁用缓存，强制重新分析')
    parser.add_argument('--clear-cache', action='store_true', help='清除缓存后退出')

    args = parser.parse_args()

    # 清除缓存
    if args.clear_cache:
        from cache import clear_all_cache
        count = clear_all_cache()
        print(f"已清除 {count} 个缓存文件")
        return 0

    # 批量处理模式
    if args.batch:
        summary = batch_process(
            directory=args.batch,
            output_file=args.output,
            threshold_minutes=args.threshold,
            verbose=args.verbose
        )
        logger.info("批量处理任务完成")
        return 0

    # 流式处理模式（监听目录）
    if args.watch:
        start_watching(
            watch_dir=args.watch,
            threshold_minutes=args.threshold,
            output_dir=args.watch_output
        )
        return 0

    # 单文件模式需要 --input
    if not args.input:
        parser.error("单文件模式需要指定 --input 参数")
        return 1

    # 确定 processings_path
    if args.processings:
        processings_path = args.processings
    else:
        processings_path = str(Path(args.input).parent / "sample_processings.json")

    # 初始化缓存
    cache = get_cache()

    # 检查缓存命中（单文件模式）
    if not args.no_cache:
        cached_result = cache.get(args.input, processings_path, args.threshold)
        if cached_result is not None:
            print(f"[缓存命中] 直接读取缓存结果，跳过分析")
            # cached_result 结构: {"report_path", "processings_path", "threshold_minutes", "cached_at", "result": {...}}
            result_data = cached_result.get('result', cached_result)
            escalations = result_data.get('escalations', [])
            reports_with_critical = result_data.get('reports_with_critical', [])
            critical_count = result_data.get('critical_count', 0)
            escalation_count = len(escalations)
            print(f"缓存结果: 危急报告 {critical_count} 条，漏传 {escalation_count} 条")
            generate_report(escalations, reports_with_critical)
            if args.output:
                with open(args.output, 'w', encoding='utf-8') as f:
                    json.dump(cached_result, f, ensure_ascii=False, indent=2)
                print(f"\n[OK] 结果已保存到: {args.output}")
            return 0

    # 加载数据
    logger.info(f"[1/4] 加载报告数据: {args.input}")
    print(f"[1/4] 加载报告数据: {args.input}")
    reports = load_json(args.input)
    logger.info(f"成功加载 {len(reports)} 条报告记录")

    logger.info(f"[2/4] 加载处理记录: {processings_path}")
    print(f"[2/4] 加载处理记录: {processings_path}")
    try:
        processings = load_json(processings_path)
        logger.info(f"成功加载 {len(processings)} 条处理记录")
    except FileNotFoundError:
        logger.warning(f"处理记录文件不存在: {processings_path}，将仅分析报告中的危急标识")
        print(f"[WARNING] 处理记录文件不存在: {processings_path}，将仅分析报告中的危急标识")
        processings = []

    # NLP 危急表述抽取
    logger.info("[3/4] NLP 危急表述分析...")
    print(f"[3/4] NLP 危急表述分析...")
    with tqdm(total=len(reports), desc="NLP分析", unit="报告") as pbar:
        reports_with_critical = []
        for report in reports:
            result = find_critical_findings([report])
            reports_with_critical.extend(result)
            pbar.update(1)
    critical_count = sum(1 for r in reports_with_critical if r.get('is_critical'))
    logger.info(f"NLP 分析完成，发现 {critical_count} 条危急报告")
    print(f"NLP 分析完成，发现 {critical_count} 条危急报告")

    # 时间窗口对齐 + 状态分类
    logger.info(f"[4/4] 时间窗口对齐与漏传推断 (阈值: {args.threshold}分钟)...")
    print(f"[4/4] 时间窗口对齐与漏传推断...")
    aligned = align_and_classify(reports_with_critical, processings, threshold_minutes=args.threshold)
    logger.info(f"时间窗口对齐完成，{len(aligned)} 条记录已分类")

    # 漏传推断
    escalations = infer_escalations(reports_with_critical, aligned, threshold_minutes=args.threshold)
    escalation_count = len(escalations)
    logger.info(f"漏传推断完成，发现 {escalation_count} 条漏传记录")
    print(f"漏传推断完成，发现 {escalation_count} 条漏传记录")

    # 生成彩色 CLI 报告
    generate_report(escalations, reports_with_critical)

    # 保存到缓存
    cache_result = {
        "total_reports": len(reports),
        "critical_count": critical_count,
        "escalations": [e.to_dict() if hasattr(e, 'to_dict') else e for e in escalations],
        "reports_with_critical": reports_with_critical,
        "threshold_minutes": args.threshold,
    }
    cache.set(args.input, processings_path, args.threshold, cache_result)

    # 可选：输出 JSON 结果
    if args.output:
        output_data = {
            "total_reports": len(reports),
            "critical_reports": critical_count,
            "escalations": [e.to_dict() if hasattr(e, 'to_dict') else e for e in escalations],
            "threshold_minutes": args.threshold,
        }
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, ensure_ascii=False, indent=2)
        logger.info(f"结果已保存到: {args.output}")
        print(f"\n[OK] 结果已保存到: {args.output}")

    logger.info("分析任务完成")
    return 0


if __name__ == "__main__":
    sys.exit(main())