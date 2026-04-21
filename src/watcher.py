"""
PACS 危急值追踪系统 - 文件监听与流式处理引擎
监控指定目录新出现的 JSON 文件，实时分析并输出结果
"""

import json
import logging
import time
from pathlib import Path
from typing import Optional

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileCreatedEvent, FileModifiedEvent

from adapters import load_data
from nlp.critical_finder import find_critical_findings
from rules.time_window import align_and_classify
from rules.escalation import infer_escalations
from reporter import generate_report

logger = logging.getLogger(__name__)


class JsonFileHandler(FileSystemEventHandler):
    """监听 JSON 文件创建/修改事件"""

    def __init__(self, watch_dir: str, threshold_minutes: int = 30,
                 output_dir: Optional[str] = None, debounce_seconds: float = 1.0):
        super().__init__()
        self.watch_dir = Path(watch_dir)
        self.threshold_minutes = threshold_minutes
        self.output_dir = Path(output_dir) if output_dir else self.watch_dir / "output"
        self.debounce_seconds = debounce_seconds
        self._processing_files: set[str] = set()
        self._last_processed: dict[str, float] = {}

        # 确保输出目录存在
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _should_process(self, filepath: str) -> bool:
        """防抖：避免同一文件在短时间被重复处理"""
        now = time.time()
        last_time = self._last_processed.get(filepath, 0)
        if now - last_time < self.debounce_seconds:
            return False
        self._last_processed[filepath] = now
        return True

    def _process_file(self, filepath: str):
        """处理单个 JSON 文件"""
        if filepath in self._processing_files:
            return

        file_path = Path(filepath)
        if file_path.suffix.lower() != '.json':
            return

        if not self._should_process(filepath):
            return

        self._processing_files.add(filepath)
        try:
            print(f"\n[Watcher] 检测到文件变化: {filepath}")
            logger.info(f"开始处理文件: {filepath}")

            # 加载报告数据
            with open(filepath, 'r', encoding='utf-8') as f:
                reports = json.load(f)

            if not isinstance(reports, list):
                reports = [reports]

            print(f"[Watcher] 加载 {len(reports)} 条报告记录")
            logger.info(f"加载 {len(reports)} 条报告记录")

            # 查找同目录下的处理记录
            processings_path = file_path.parent / "sample_processings.json"
            try:
                with open(processings_path, 'r', encoding='utf-8') as f:
                    processings = json.load(f)
            except FileNotFoundError:
                logger.warning(f"处理记录文件不存在: {processings_path}")
                processings = []

            # NLP 危急表述抽取
            reports_with_critical = find_critical_findings(reports)
            critical_count = sum(1 for r in reports_with_critical if r.get('is_critical'))
            print(f"[Watcher] NLP 分析完成，发现 {critical_count} 条危急报告")

            # 时间窗口对齐
            aligned = align_and_classify(
                reports_with_critical,
                processings,
                threshold_minutes=self.threshold_minutes
            )

            # 漏传推断
            escalations = infer_escalations(reports_with_critical, aligned)
            escalation_count = len(escalations)
            print(f"[Watcher] 漏传推断完成，发现 {escalation_count} 条漏传记录")

            # 生成彩色报告
            generate_report(escalations, reports_with_critical)

            # 保存结果到输出目录
            output_file = self.output_dir / f"escalation_{file_path.stem}_{int(time.time())}.json"
            output_data = {
                "source_file": str(filepath),
                "processed_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "total_reports": len(reports),
                "critical_reports": critical_count,
                "escalations": [e.to_dict() if hasattr(e, 'to_dict') else e for e in escalations],
                "threshold_minutes": self.threshold_minutes,
            }
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(output_data, f, ensure_ascii=False, indent=2)

            print(f"[Watcher] 结果已保存: {output_file}")
            logger.info(f"文件处理完成: {filepath} -> {output_file}")

        except json.JSONDecodeError as e:
            print(f"[Watcher] JSON 解析错误: {filepath}, 错误: {e}")
            logger.error(f"JSON 解析错误: {filepath}, 错误: {e}")
        except Exception as e:
            print(f"[Watcher] 处理文件失败: {filepath}, 错误: {e}")
            logger.error(f"处理文件失败: {filepath}, 错误: {e}")
        finally:
            self._processing_files.discard(filepath)

    def on_created(self, event):
        """文件创建事件"""
        if not event.is_directory:
            self._process_file(event.src_path)

    def on_modified(self, event):
        """文件修改事件（部分编辑器会触发）"""
        if not event.is_directory:
            self._process_file(event.src_path)


def start_watching(watch_dir: str, threshold_minutes: int = 30,
                   output_dir: Optional[str] = None, debounce_seconds: float = 1.0):
    """
    启动目录监听

    Args:
        watch_dir: 要监听的目录路径
        threshold_minutes: 超时阈值（分钟）
        output_dir: 结果输出目录（默认为 watch_dir/output）
        debounce_seconds: 防抖时间（秒），避免同一文件被重复处理
    """
    watch_path = Path(watch_dir)
    if not watch_path.exists():
        watch_path.mkdir(parents=True, exist_ok=True)
        print(f"[Watcher] 目录不存在，已创建: {watch_dir}")
        logger.info(f"创建监听目录: {watch_dir}")

    print(f"[Watcher] 开始监听目录: {watch_dir}")
    print(f"[Watcher] 阈值: {threshold_minutes} 分钟")
    print(f"[Watcher] 输出目录: {output_dir or (watch_path / 'output')}")
    print(f"[Watcher] 按 Ctrl+C 停止监听")
    logger.info(f"启动文件监听: {watch_dir}")

    event_handler = JsonFileHandler(
        watch_dir=watch_dir,
        threshold_minutes=threshold_minutes,
        output_dir=output_dir,
        debounce_seconds=debounce_seconds
    )

    observer = Observer()
    observer.schedule(event_handler, str(watch_path), recursive=False)
    observer.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[Watcher] 停止监听...")
        logger.info("停止文件监听")
        observer.stop()

    observer.join()
    print("[Watcher] 监听已停止")
    logger.info("Watcher 已关闭")
