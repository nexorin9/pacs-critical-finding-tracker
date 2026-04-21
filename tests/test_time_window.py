"""时间窗口对齐引擎测试"""

import pytest
from datetime import datetime, timedelta
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from src.rules.time_window import align_report_with_processing, batch_align


class TestAlignReportWithProcessing:
    """测试 align_report_with_processing 函数"""

    def test_no_processing_records(self):
        """无处理记录 -> 未处理"""
        report_time = datetime.now()
        result = align_report_with_processing(
            report_id='R001',
            report_time=report_time,
            processing_records=[],
            threshold_minutes=30.0
        )
        assert result.status == 'unprocessed'
        assert result.processing_time is None
        assert result.time_diff_minutes is None

    def test_processed_within_threshold(self):
        """时间窗口内处理 -> 已处理"""
        report_time = datetime.now()
        processing_time = report_time + timedelta(minutes=20)
        result = align_report_with_processing(
            report_id='R001',
            report_time=report_time,
            processing_records=[{'report_id': 'R001', 'processing_time': processing_time.isoformat()}],
            threshold_minutes=30.0
        )
        assert result.status == 'processed'
        assert result.time_diff_minutes == 20.0

    def test_processing_exceeds_threshold(self):
        """超过时间窗口 -> 处理中"""
        report_time = datetime.now()
        processing_time = report_time + timedelta(minutes=45)
        result = align_report_with_processing(
            report_id='R001',
            report_time=report_time,
            processing_records=[{'report_id': 'R001', 'processing_time': processing_time.isoformat()}],
            threshold_minutes=30.0
        )
        assert result.status == 'processing'
        assert result.time_diff_minutes == 45.0

    def test_multiple_processing_records_uses_first(self):
        """多条处理记录时使用最早的处理时间"""
        report_time = datetime.now()
        first_processing = report_time + timedelta(minutes=10)
        second_processing = report_time + timedelta(minutes=50)
        result = align_report_with_processing(
            report_id='R001',
            report_time=report_time,
            processing_records=[
                {'report_id': 'R001', 'processing_time': second_processing.isoformat()},
                {'report_id': 'R001', 'processing_time': first_processing.isoformat()},
            ],
            threshold_minutes=30.0
        )
        assert result.status == 'processed'
        assert result.time_diff_minutes == 10.0

    def test_custom_threshold(self):
        """自定义时间窗口阈值"""
        report_time = datetime.now()
        processing_time = report_time + timedelta(minutes=25)
        result = align_report_with_processing(
            report_id='R001',
            report_time=report_time,
            processing_records=[{'report_id': 'R001', 'processing_time': processing_time.isoformat()}],
            threshold_minutes=20.0  # 更严格的阈值
        )
        assert result.status == 'processing'
        assert result.time_diff_minutes == 25.0


class TestBatchAlign:
    """测试批量对齐功能"""

    def test_batch_align_with_data(self):
        """测试批量对齐正常数据"""
        reports = [
            {'id': 'R001', 'report_time': datetime.now().isoformat()},
            {'id': 'R002', 'report_time': datetime.now().isoformat()},
        ]
        processings = [
            {'report_id': 'R001', 'processing_time': (datetime.now() + timedelta(minutes=20)).isoformat()},
        ]
        results = batch_align(reports, processings, threshold_minutes=30.0)

        assert len(results) == 2
        assert results[0].report_id == 'R001'
        assert results[0].status == 'processed'
        assert results[1].report_id == 'R002'
        assert results[1].status == 'unprocessed'

    def test_batch_align_empty_reports(self):
        """测试空报告列表"""
        results = batch_align([], [], threshold_minutes=30.0)
        assert len(results) == 0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])