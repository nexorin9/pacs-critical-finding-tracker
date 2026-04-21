"""漏传推断引擎测试"""

import pytest
from datetime import datetime, timedelta
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from src.rules.escalation import (
    RiskConfig,
    EscalationRecord,
    DeptCapabilityConfig,
    infer_escalations,
    get_escalation_summary,
)


class TestRiskConfig:
    """测试风险等级配置"""

    def test_high_risk_above_30min(self):
        """超时 >30min 为高危"""
        assert RiskConfig.get_risk_level(31.0) == 'high'
        assert RiskConfig.get_risk_level(60.0) == 'high'
        assert RiskConfig.get_risk_level(100.0) == 'high'

    def test_medium_risk_between_15_and_30min(self):
        """超时 15-30min 为中危"""
        assert RiskConfig.get_risk_level(15.0) == 'medium'
        assert RiskConfig.get_risk_level(20.0) == 'medium'
        assert RiskConfig.get_risk_level(29.9) == 'medium'

    def test_low_risk_below_15min(self):
        """超时 <15min 为低危"""
        assert RiskConfig.get_risk_level(0.0) == 'low'
        assert RiskConfig.get_risk_level(5.0) == 'low'
        assert RiskConfig.get_risk_level(14.9) == 'low'

    def test_none_risk_with_no_time_diff(self):
        """无超时数据时返回 high（无处理记录视为高危）"""
        assert RiskConfig.get_risk_level(None) == 'high'


class TestEscalationRecord:
    """测试漏传记录数据类"""

    def test_to_dict(self):
        """测试字典转换"""
        report_time = datetime(2026, 4, 21, 10, 0, 0)
        escalation = EscalationRecord(
            report_id='R001',
            patient_id='P001',
            patient_name='张三',
            report_time=report_time,
            critical_type='肺栓塞',
            critical_description='疑似肺栓塞，请紧急处理',
            processing_time=None,
            time_diff_minutes=45.0,
            risk_level='high',
            department='放射科',
            findings='双肺多发充盈缺损',
        )
        d = escalation.to_dict()
        assert d['report_id'] == 'R001'
        assert d['patient_id'] == 'P001'
        assert d['patient_name'] == '张三'
        assert d['critical_type'] == '肺栓塞'
        assert d['risk_level'] == 'high'
        assert d['time_diff_minutes'] == 45.0


class TestInferEscalations:
    """测试漏传推断功能"""

    def test_high_risk_escalation(self):
        """测试高危漏传推断"""
        reports = [{
            'id': 'R001',
            'report_time': datetime(2026, 4, 21, 10, 0, 0).isoformat(),
            'patient_id': 'P001',
            'patient_name': '张三',
            'is_critical': True,
            'critical_type': '肺栓塞',
            'critical_description': '疑似肺栓塞',
            'department': '放射科',
            'findings': '双肺多发充盈缺损',
        }]
        time_window_results = [{
            'report_id': 'R001',
            'status': 'processing',
            'processing_time': datetime(2026, 4, 21, 10, 45, 0),
            'time_diff_minutes': 45.0,
        }]

        # 模拟 time_window 结果对象的属性访问
        class TWResult:
            def __init__(self, report_id, status, processing_time, time_diff_minutes):
                self.report_id = report_id
                self.status = status
                self.processing_time = processing_time
                self.time_diff_minutes = time_diff_minutes

        tw_results = [TWResult('R001', 'processing', datetime(2026, 4, 21, 10, 45, 0), 45.0)]

        escalations = infer_escalations(reports, tw_results, threshold_minutes=30.0)
        assert len(escalations) == 1
        assert escalations[0].risk_level == 'high'
        assert escalations[0].time_diff_minutes == 45.0

    def test_medium_risk_escalation(self):
        """测试中危漏传推断"""
        reports = [{
            'id': 'R002',
            'report_time': datetime(2026, 4, 21, 10, 0, 0).isoformat(),
            'patient_id': 'P002',
            'patient_name': '李四',
            'is_critical': True,
            'critical_type': '主动脉夹层',
            'critical_description': '主动脉壁内膜片影',
            'department': '放射科',
        }]

        class TWResult:
            def __init__(self, report_id, status, processing_time, time_diff_minutes):
                self.report_id = report_id
                self.status = status
                self.processing_time = processing_time
                self.time_diff_minutes = time_diff_minutes

        tw_results = [TWResult('R002', 'processing', datetime(2026, 4, 21, 10, 20, 0), 20.0)]

        escalations = infer_escalations(reports, tw_results, threshold_minutes=30.0)
        assert len(escalations) == 1
        assert escalations[0].risk_level == 'medium'

    def test_unprocessed_without_time_diff(self):
        """测试未处理（无处理记录）"""
        reports = [{
            'id': 'R003',
            'report_time': datetime(2026, 4, 21, 10, 0, 0).isoformat(),
            'patient_id': 'P003',
            'patient_name': '王五',
            'is_critical': True,
            'critical_type': '气胸',
            'critical_description': '左侧气胸',
            'department': '放射科',
        }]

        class TWResult:
            def __init__(self, report_id, status, processing_time, time_diff_minutes):
                self.report_id = report_id
                self.status = status
                self.processing_time = processing_time
                self.time_diff_minutes = time_diff_minutes

        tw_results = [TWResult('R003', 'unprocessed', None, None)]

        escalations = infer_escalations(reports, tw_results, threshold_minutes=30.0)
        assert len(escalations) == 1
        # 无处理记录时 risk_level 为 high
        assert escalations[0].risk_level == 'high'

    def test_processed_status_not_escalated(self):
        """已处理状态不应生成漏传"""
        reports = [{
            'id': 'R004',
            'report_time': datetime(2026, 4, 21, 10, 0, 0).isoformat(),
            'patient_id': 'P004',
            'patient_name': '赵六',
            'is_critical': True,
            'critical_type': '肺栓塞',
        }]

        class TWResult:
            def __init__(self, report_id, status, processing_time, time_diff_minutes):
                self.report_id = report_id
                self.status = status
                self.processing_time = processing_time
                self.time_diff_minutes = time_diff_minutes

        tw_results = [TWResult('R004', 'processed', datetime(2026, 4, 21, 10, 10, 0), 10.0)]

        escalations = infer_escalations(reports, tw_results, threshold_minutes=30.0)
        assert len(escalations) == 0

    def test_non_critical_report_not_escalated(self):
        """非危急报告不应生成漏传"""
        reports = [{
            'id': 'R005',
            'report_time': datetime(2026, 4, 21, 10, 0, 0).isoformat(),
            'patient_id': 'P005',
            'patient_name': '孙七',
            'is_critical': False,
            'critical_type': '',
        }]

        class TWResult:
            def __init__(self, report_id, status, processing_time, time_diff_minutes):
                self.report_id = report_id
                self.status = status
                self.processing_time = processing_time
                self.time_diff_minutes = time_diff_minutes

        tw_results = [TWResult('R005', 'processing', datetime(2026, 4, 21, 10, 45, 0), 45.0)]

        escalations = infer_escalations(reports, tw_results, threshold_minutes=30.0)
        assert len(escalations) == 0


class TestGetEscalationSummary:
    """测试漏传汇总统计"""

    def test_summary_stats(self):
        """测试汇总统计"""
        escalations = [
            EscalationRecord(
                report_id='R001', patient_id='P001', patient_name='张三',
                report_time=datetime.now(), critical_type='肺栓塞',
                critical_description='', processing_time=None, time_diff_minutes=45.0,
                risk_level='high', department='放射科', findings='',
            ),
            EscalationRecord(
                report_id='R002', patient_id='P002', patient_name='李四',
                report_time=datetime.now(), critical_type='主动脉夹层',
                critical_description='', processing_time=None, time_diff_minutes=20.0,
                risk_level='medium', department='放射科', findings='',
            ),
            EscalationRecord(
                report_id='R003', patient_id='P003', patient_name='王五',
                report_time=datetime.now(), critical_type='气胸',
                critical_description='', processing_time=None, time_diff_minutes=10.0,
                risk_level='low', department='心内科', findings='',
            ),
        ]

        summary = get_escalation_summary(escalations)

        assert summary['total'] == 3
        assert summary['high_risk'] == 1
        assert summary['medium_risk'] == 1
        assert summary['low_risk'] == 1
        assert summary['avg_time_diff_minutes'] == 25.0
        assert '放射科' in summary['department_stats']
        assert '肺栓塞' in summary['type_stats']


class TestDeptCapability:
    """测试科室能力感知"""

    def setup_method(self):
        """设置测试用的科室能力配置"""
        self.dept_config = DeptCapabilityConfig()
        config_path = os.path.join(
            os.path.dirname(__file__), '..', 'data', 'dept_capability.yaml'
        )
        if os.path.exists(config_path):
            self.dept_config.load_from_yaml(config_path)

    def test_load_dept_capability_config(self):
        """测试科室能力配置加载"""
        assert len(self.dept_config._dept_map) > 0
        # 验证急诊科是24小时
        er_cap = self.dept_config.get_capability('急诊科')
        assert er_cap.is_24h is True
        assert er_cap.capability_level == 'high'

    def test_24h_department_not_off_hours(self):
        """测试24小时科室不在非工作时间"""
        # 周六 3:00 应该不算非工作时间（急诊科24小时）
        saturday_3am = datetime(2026, 4, 25, 3, 0, 0)  # 周六
        er_cap = self.dept_config.get_capability('急诊科')
        assert self.dept_config.is_off_hours(er_cap, saturday_3am) is False

    def test_non_24h_department_off_hours(self):
        """测试非24小时科室在非工作时间"""
        # 周六 3:00 应该算非工作时间（心内科非24小时）
        saturday_3am = datetime(2026, 4, 25, 3, 0, 0)  # 周六
        card_cap = self.dept_config.get_capability('心内科')
        assert self.dept_config.is_off_hours(card_cap, saturday_3am) is True

    def test_workday_off_hours(self):
        """测试工作日非工作时段"""
        # 周一 20:00 应该算非工作时间
        monday_8pm = datetime(2026, 4, 20, 20, 0, 0)  # 周一
        card_cap = self.dept_config.get_capability('心内科')
        assert self.dept_config.is_off_hours(card_cap, monday_8pm) is True

    def test_workday_work_hours(self):
        """测试工作日工作时段不算非工作时间"""
        # 周一 10:00 应该算工作时间
        monday_10am = datetime(2026, 4, 20, 10, 0, 0)  # 周一
        card_cap = self.dept_config.get_capability('心内科')
        assert self.dept_config.is_off_hours(card_cap, monday_10am) is False

    def test_no_capability_department(self):
        """测试无处理能力科室（如病案室）"""
        # 病案室不应该算作能处理的科室
        assert self.dept_config.can_handle('病案室') is False
        assert self.dept_config.can_handle('后勤科') is False
        assert self.dept_config.can_handle('设备科') is False

    def test_normal_department_can_handle(self):
        """测试正常科室可以处理"""
        assert self.dept_config.can_handle('急诊科') is True
        assert self.dept_config.can_handle('放射科') is True
        assert self.dept_config.can_handle('心内科') is True

    def test_capability_coefficients(self):
        """测试能力系数"""
        assert self.dept_config.get_capability_coefficient('high') == 1.0
        assert self.dept_config.get_capability_coefficient('medium') == 0.85
        assert self.dept_config.get_capability_coefficient('low') == 0.7

    def test_off_hours_coefficient(self):
        """测试非工作时间系数"""
        assert self.dept_config.get_off_hours_coefficient() == 0.6


class TestRiskAdjustmentWithDeptCapability:
    """测试基于科室能力的风险等级调整"""

    def setup_method(self):
        """设置测试用的科室能力配置"""
        self.dept_config = DeptCapabilityConfig()
        config_path = os.path.join(
            os.path.dirname(__file__), '..', 'data', 'dept_capability.yaml'
        )
        if os.path.exists(config_path):
            self.dept_config.load_from_yaml(config_path)

    def test_high_capability_department_no_adjustment(self):
        """高能力科室（如急诊科）不做风险调整"""
        # 45分钟超时，急诊科（高能力）
        risk_level, adj_info = RiskConfig.get_adjusted_risk_level(
            45.0, '急诊科', self.dept_config
        )
        assert risk_level == 'high'
        assert adj_info['is_true_escalation'] is True

    def test_no_capability_department_not_escalation(self):
        """无处理能力科室不计入漏传"""
        # 60分钟超时，病案室（无处理能力）
        risk_level, adj_info = RiskConfig.get_adjusted_risk_level(
            60.0, '病案室', self.dept_config
        )
        assert risk_level == 'none'
        assert adj_info['is_true_escalation'] is False
        assert '无处理能力' in adj_info['adjustment_reason']

    def test_low_time_diff_below_threshold_not_true_escalation(self):
        """低于阈值的超时不算真漏传"""
        # 10分钟超时（低于15分钟阈值）
        risk_level, adj_info = RiskConfig.get_adjusted_risk_level(
            10.0, '急诊科', self.dept_config
        )
        assert risk_level == 'low'
        assert adj_info['is_true_escalation'] is False

    def test_true_escalation_vs_dept_cannot_handle(self):
        """测试真漏传 vs 科室无法处理的区分"""
        # 真漏传：急诊科60分钟超时
        risk_level1, adj_info1 = RiskConfig.get_adjusted_risk_level(
            60.0, '急诊科', self.dept_config
        )
        assert adj_info1['is_true_escalation'] is True

        # 科室无法处理：病案室60分钟超时
        risk_level2, adj_info2 = RiskConfig.get_adjusted_risk_level(
            60.0, '病案室', self.dept_config
        )
        assert adj_info2['is_true_escalation'] is False
        assert risk_level2 == 'none'


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
