"""时间窗口对齐引擎模块

将放射科报告时间戳与HIS处理记录时间戳按报告ID对齐，
计算「从报告发出到临床处理」的间隔时长，
识别「已处理」「处理中」「未处理」三种状态。
"""

from datetime import datetime
from typing import Optional
from dataclasses import dataclass


@dataclass
class TimeWindowResult:
    """时间窗口对齐结果"""
    report_id: str
    status: str  # 'processed', 'processing', 'unprocessed'
    processing_time: Optional[datetime] = None
    time_diff_minutes: Optional[float] = None
    threshold_minutes: float = 30.0


def align_report_with_processing(
    report_id: str,
    report_time: datetime,
    processing_records: list,
    threshold_minutes: float = 30.0
) -> TimeWindowResult:
    """将报告与处理记录对齐，计算时间差和状态

    Args:
        report_id: 报告ID
        report_time: 报告发布时间
        processing_records: 该报告的所有处理记录列表
        threshold_minutes: 时间窗口阈值（分钟），默认30分钟

    Returns:
        TimeWindowResult: 对齐结果，包含状态判定
    """
    if not processing_records:
        # 没有处理记录 -> 未处理
        return TimeWindowResult(
            report_id=report_id,
            status='unprocessed',
            processing_time=None,
            time_diff_minutes=None,
            threshold_minutes=threshold_minutes
        )

    # 找到最早的处理时间
    processing_records.sort(key=lambda x: x.get('processing_time', ''))
    first_processing = processing_records[0]
    processing_time_str = first_processing.get('processing_time', '')

    if not processing_time_str:
        return TimeWindowResult(
            report_id=report_id,
            status='unprocessed',
            processing_time=None,
            time_diff_minutes=None,
            threshold_minutes=threshold_minutes
        )

    # 解析处理时间
    try:
        if isinstance(processing_time_str, datetime):
            processing_time = processing_time_str
        else:
            processing_time = datetime.fromisoformat(processing_time_str.replace('Z', '+00:00'))
    except (ValueError, TypeError):
        # 时间解析失败，视为未处理
        return TimeWindowResult(
            report_id=report_id,
            status='unprocessed',
            processing_time=None,
            time_diff_minutes=None,
            threshold_minutes=threshold_minutes
        )

    # 计算时间差（分钟）
    time_diff = (processing_time - report_time).total_seconds() / 60.0

    # 判断状态
    if time_diff <= threshold_minutes:
        status = 'processed'
    else:
        status = 'processing'

    return TimeWindowResult(
        report_id=report_id,
        status=status,
        processing_time=processing_time,
        time_diff_minutes=time_diff,
        threshold_minutes=threshold_minutes
    )


def batch_align(reports: list, processings: list, threshold_minutes: float = 30.0) -> list:
    """批量对齐报告与处理记录

    Args:
        reports: 报告列表，每条包含 id, report_time
        processings: 处理记录列表，按 report_id 分组
        threshold_minutes: 时间窗口阈值

    Returns:
        list[TimeWindowResult]: 对齐结果列表
    """
    # 按 report_id 构建处理记录映射
    processing_map = {}
    for proc in processings:
        report_id = proc.get('report_id')
        if report_id not in processing_map:
            processing_map[report_id] = []
        processing_map[report_id].append(proc)

    results = []
    for report in reports:
        report_id = report.get('id', report.get('report_id', ''))
        report_time_str = report.get('report_time', report.get('created_at', ''))

        if not report_time_str:
            results.append(TimeWindowResult(
                report_id=report_id,
                status='unprocessed',
                threshold_minutes=threshold_minutes
            ))
            continue

        try:
            if isinstance(report_time_str, datetime):
                report_time = report_time_str
            else:
                report_time = datetime.fromisoformat(report_time_str.replace('Z', '+00:00'))
        except (ValueError, TypeError):
            results.append(TimeWindowResult(
                report_id=report_id,
                status='unprocessed',
                threshold_minutes=threshold_minutes
            ))
            continue

        records = processing_map.get(report_id, [])
        result = align_report_with_processing(
            report_id=report_id,
            report_time=report_time,
            processing_records=records,
            threshold_minutes=threshold_minutes
        )
        results.append(result)

    return results


def align_and_classify(
    reports: list,
    processings: list,
    threshold_minutes: float = 30.0
) -> list:
    """
    批量对齐报告与处理记录，并判断处理状态

    Args:
        reports: 报告列表（已含危急标识，来自NLP引擎）
        processings: 处理记录列表
        threshold_minutes: 时间窗口阈值

    Returns:
        list[TimeWindowResult]: 对齐结果列表
    """
    # 按 report_id 构建处理记录映射
    processing_map = {}
    for proc in processings:
        report_id = proc.get('report_id')
        if report_id not in processing_map:
            processing_map[report_id] = []
        processing_map[report_id].append(proc)

    results = []
    for report in reports:
        report_id = report.get('report_id', '')
        report_time_str = report.get('report_time', '')

        if not report_time_str:
            results.append(TimeWindowResult(
                report_id=report_id,
                status='unprocessed',
                threshold_minutes=threshold_minutes
            ))
            continue

        try:
            if isinstance(report_time_str, datetime):
                report_time = report_time_str
            else:
                report_time = datetime.strptime(report_time_str, "%Y-%m-%d %H:%M:%S")
        except (ValueError, TypeError):
            results.append(TimeWindowResult(
                report_id=report_id,
                status='unprocessed',
                threshold_minutes=threshold_minutes
            ))
            continue

        records = processing_map.get(report_id, [])
        result = align_report_with_processing(
            report_id=report_id,
            report_time=report_time,
            processing_records=records,
            threshold_minutes=threshold_minutes
        )
        results.append(result)

    return results