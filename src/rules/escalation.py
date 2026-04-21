"""漏传推断引擎模块

基于时间窗口规则，对「已报未处理」超时的危急值生成漏传推断，
输出漏传记录清单（含报告ID、患者ID、报告时间、危急类型、超时时长、风险等级）。

风险等级规则：
- 超时 >30min 为高危
- 超时 15-30min 为中危
- 超时 <15min 为低危

科室能力感知：
- 根据科室24小时值班能力调整风险等级
- 区分「真漏传」与「科室本身无法处理」
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Literal, Dict, Any
import yaml
import os

# 风险等级枚举
RiskLevel = Literal['high', 'medium', 'low', 'none']

# 科室能力等级
CapabilityLevel = Literal['high', 'medium', 'low']


@dataclass
class DeptCapability:
    """科室处理能力配置"""
    name: str
    code: str
    is_24h: bool
    off_hours: list = field(default_factory=list)
    avg_processing_minutes: float = 45.0
    capability_level: CapabilityLevel = 'medium'

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'DeptCapability':
        """从字典创建科室能力配置"""
        return cls(
            name=data.get('name', ''),
            code=data.get('code', ''),
            is_24h=data.get('is_24h', False),
            off_hours=data.get('off_hours', []),
            avg_processing_minutes=data.get('avg_processing_minutes', 45.0),
            capability_level=data.get('capability_level', 'medium'),
        )


class DeptCapabilityConfig:
    """科室能力配置管理器"""
    _instance = None
    _config = None
    _dept_map: Dict[str, DeptCapability] = {}
    _default_dept: Dict[str, Any] = {}
    _no_capability_depts: list = []
    _risk_adjustment: Dict[str, Any] = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def load_from_yaml(self, yaml_path: str) -> None:
        """从YAML文件加载科室能力配置

        Args:
            yaml_path: YAML配置文件路径
        """
        if not os.path.exists(yaml_path):
            print(f"警告：科室能力配置文件不存在: {yaml_path}")
            return

        with open(yaml_path, 'r', encoding='utf-8') as f:
            self._config = yaml.safe_load(f)

        # 构建科室映射
        self._dept_map = {}
        departments = self._config.get('departments', [])
        for dept_data in departments:
            dept = DeptCapability.from_dict(dept_data)
            self._dept_map[dept.name] = dept
            self._dept_map[dept.code] = dept

        # 默认科室配置
        self._default_dept = self._config.get('default_department', {
            'is_24h': False,
            'off_hours': ['18:00-08:00', '周六周日全天'],
            'avg_processing_minutes': 45,
            'capability_level': 'medium',
        })

        # 风险调整配置
        self._risk_adjustment = self._config.get('risk_adjustment', {})

        # 无法处理科室列表
        self._no_capability_depts = self._risk_adjustment.get(
            'no_capability_departments', []
        )

    def get_capability(self, department: str) -> DeptCapability:
        """获取科室处理能力

        Args:
            department: 科室名称

        Returns:
            DeptCapability: 科室能力配置
        """
        if department in self._dept_map:
            return self._dept_map[department]

        # 返回默认配置
        return DeptCapability(
            name=department,
            code='',
            is_24h=self._default_dept.get('is_24h', False),
            off_hours=self._default_dept.get('off_hours', []),
            avg_processing_minutes=self._default_dept.get('avg_processing_minutes', 45.0),
            capability_level=self._default_dept.get('capability_level', 'medium'),
        )

    def is_off_hours(self, dept_capability: DeptCapability, dt: datetime) -> bool:
        """判断是否在非工作时间

        Args:
            dept_capability: 科室能力
            dt: 待判断时间

        Returns:
            bool: 是否在非工作时间
        """
        if dept_capability.is_24h:
            return False

        # 简单判断：工作日18:00-08:00为非工作时间，周末全天非工作时间
        hour = dt.hour
        weekday = dt.weekday()

        # 周六周日
        if weekday >= 5:
            return True

        # 工作日非工作时段
        if hour < 8 or hour >= 18:
            return True

        return False

    def can_handle(self, department: str) -> bool:
        """判断科室是否有处理能力

        Args:
            department: 科室名称

        Returns:
            bool: 科室是否能处理危急值
        """
        return department not in self._no_capability_depts

    def get_capability_coefficient(self, capability_level: CapabilityLevel) -> float:
        """获取能力系数

        Args:
            capability_level: 能力等级

        Returns:
            float: 能力系数
        """
        coefficients = self._risk_adjustment.get('capability_coefficients', {
            'high': 1.0,
            'medium': 0.85,
            'low': 0.7,
        })
        return coefficients.get(capability_level, 1.0)

    def get_off_hours_coefficient(self) -> float:
        """获取非工作时间系数

        Returns:
            float: 非工作时间系数
        """
        return self._risk_adjustment.get('off_hours_coefficient', 0.6)


class RiskConfig:
    """风险等级配置"""
    HIGH_THRESHOLD_MINUTES = 30.0   # >30min 为高危
    MEDIUM_THRESHOLD_MINUTES = 15.0  # 15-30min 为中危
    LOW_THRESHOLD_MINUTES = 0.0     # <15min 为低危

    @classmethod
    def get_risk_level(cls, time_diff_minutes: Optional[float]) -> RiskLevel:
        """根据超时时长判断风险等级

        Args:
            time_diff_minutes: 超时时长（分钟），None表示无处理记录（视为高危）

        Returns:
            RiskLevel: 风险等级
        """
        if time_diff_minutes is None:
            # 无处理记录视为高危
            return 'high'

        if time_diff_minutes >= cls.HIGH_THRESHOLD_MINUTES:
            return 'high'
        elif time_diff_minutes >= cls.MEDIUM_THRESHOLD_MINUTES:
            return 'medium'
        else:
            return 'low'

    @classmethod
    def get_adjusted_risk_level(
        cls,
        time_diff_minutes: Optional[float],
        department: str,
        dept_config: DeptCapabilityConfig,
        report_time: Optional[datetime] = None
    ) -> tuple[RiskLevel, Dict[str, Any]]:
        """根据超时时长和科室能力调整风险等级

        Args:
            time_diff_minutes: 超时时长（分钟）
            department: 科室名称
            dept_config: 科室能力配置管理器
            report_time: 报告时间（用于判断是否非工作时间）

        Returns:
            tuple: (调整后的风险等级, 调整信息字典)
        """
        adjustment_info = {
            'original_risk': cls.get_risk_level(time_diff_minutes),
            'adjusted_risk': cls.get_risk_level(time_diff_minutes),
            'adjustment_reason': '',
            'is_true_escalation': True,  # 是否是真漏传
        }

        if time_diff_minutes is None:
            adjustment_info['adjusted_risk'] = 'high'
            adjustment_info['adjustment_reason'] = '无处理记录'
            return adjustment_info['adjusted_risk'], adjustment_info

        # 检查科室是否有处理能力
        if not dept_config.can_handle(department):
            adjustment_info['is_true_escalation'] = False
            adjustment_info['adjusted_risk'] = 'none'  # 科室无法处理，不算漏传
            adjustment_info['adjustment_reason'] = f'{department}无处理能力，不计入漏传'
            return adjustment_info['adjusted_risk'], adjustment_info

        # 获取科室能力
        dept_capability = dept_config.get_capability(department)
        capability_coeff = dept_config.get_capability_coefficient(
            dept_capability.capability_level
        )

        # 计算调整后的阈值
        adjusted_threshold = time_diff_minutes / capability_coeff

        # 判断是否非工作时间
        is_off_hours = False
        if report_time and not dept_capability.is_24h:
            is_off_hours = dept_config.is_off_hours(dept_capability, report_time)

        off_hours_coeff = dept_config.get_off_hours_coefficient() if is_off_hours else 1.0

        # 综合调整
        final_coeff = capability_coeff * off_hours_coeff
        adjusted_threshold = time_diff_minutes / final_coeff

        # 根据调整后的阈值重新计算风险等级
        if time_diff_minutes >= cls.HIGH_THRESHOLD_MINUTES / final_coeff:
            adjustment_info['adjusted_risk'] = 'high'
        elif time_diff_minutes >= cls.MEDIUM_THRESHOLD_MINUTES / final_coeff:
            adjustment_info['adjusted_risk'] = 'medium'
        else:
            adjustment_info['adjusted_risk'] = 'low'

        # 记录调整原因
        reasons = []
        if capability_coeff < 1.0:
            reasons.append(f'{department}能力等级{dept_capability.capability_level}')
        if is_off_hours:
            reasons.append('非工作时间')
        if reasons:
            adjustment_info['adjustment_reason'] = '、'.join(reasons) + '调整'

        # 判断是否为真漏传（调整后仍超时的才是真漏传）
        if time_diff_minutes < cls.MEDIUM_THRESHOLD_MINUTES:
            adjustment_info['is_true_escalation'] = False
            adjustment_info['adjustment_reason'] = f'超时{time_diff_minutes:.0f}min低于阈值，不计入真漏传'

        return adjustment_info['adjusted_risk'], adjustment_info


@dataclass
class EscalationRecord:
    """漏传记录

    包含报告ID、患者ID、报告时间、危急类型、超时时长、风险等级
    以及科室能力感知信息
    """
    report_id: str
    patient_id: str
    patient_name: str
    report_time: datetime
    critical_type: str
    critical_description: str
    processing_time: Optional[datetime]
    time_diff_minutes: Optional[float]
    risk_level: RiskLevel
    department: str = ''
    findings: str = ''
    # 新增：科室能力感知字段
    is_true_escalation: bool = True  # 是否是真漏传
    risk_adjustment_reason: str = ''  # 风险调整原因
    dept_capability_level: str = ''  # 科室能力等级

    def to_dict(self) -> dict:
        """转换为字典格式，便于JSON序列化"""
        return {
            'report_id': self.report_id,
            'patient_id': self.patient_id,
            'patient_name': self.patient_name,
            'report_time': self.report_time.isoformat() if self.report_time else None,
            'critical_type': self.critical_type,
            'critical_description': self.critical_description,
            'processing_time': self.processing_time.isoformat() if self.processing_time else None,
            'time_diff_minutes': round(self.time_diff_minutes, 2) if self.time_diff_minutes else None,
            'risk_level': self.risk_level,
            'department': self.department,
            'findings': self.findings,
            'is_true_escalation': self.is_true_escalation,
            'risk_adjustment_reason': self.risk_adjustment_reason,
            'dept_capability_level': self.dept_capability_level,
        }


def infer_escalations(
    reports_with_critical: list,
    time_window_results: list,
    threshold_minutes: float = 30.0,
    dept_config_path: Optional[str] = None
) -> list[EscalationRecord]:
    """从危急报告和时间窗口结果推断漏传记录

    Args:
        reports_with_critical: 包含危急标识的报告列表（来自NLP引擎）
        time_window_results: 时间窗口对齐结果列表
        threshold_minutes: 时间窗口阈值
        dept_config_path: 科室能力配置文件路径（可选）

    Returns:
        list[EscalationRecord]: 漏传记录列表（仅包含超时或未处理的记录）
    """
    # 加载科室能力配置
    dept_config = DeptCapabilityConfig()
    if dept_config_path and os.path.exists(dept_config_path):
        dept_config.load_from_yaml(dept_config_path)

    # 构建报告ID到报告详情的映射
    report_map = {}
    for report in reports_with_critical:
        report_id = report.get('id', report.get('report_id', ''))
        report_map[report_id] = report

    # 构建时间窗口结果映射
    tw_map = {}
    for tw in time_window_results:
        tw_map[tw.report_id] = tw

    escalations = []

    for report_id, tw_result in tw_map.items():
        # 只处理处理中或未处理的状态
        if tw_result.status == 'processed':
            continue

        # 获取报告详情
        report = report_map.get(report_id, {})

        # 判断是否为危急报告
        is_critical = report.get('is_critical', False)
        if not is_critical:
            continue

        # 计算超时时长
        time_diff = tw_result.time_diff_minutes

        # 获取科室信息
        department = report.get('department', '')

        # 获取报告时间用于判断是否非工作时间
        report_time_str = report.get('report_time', report.get('created_at', ''))
        if isinstance(report_time_str, str):
            try:
                report_time = datetime.fromisoformat(report_time_str.replace('Z', '+00:00'))
            except (ValueError, TypeError):
                report_time = None
        else:
            report_time = report_time_str

        # 判断风险等级（考虑科室能力）
        risk_level, adjustment_info = RiskConfig.get_adjusted_risk_level(
            time_diff, department, dept_config, report_time
        )

        # 跳过无风险的记录
        if risk_level == 'none':
            continue

        # 获取患者信息
        patient_id = report.get('patient_id', '')
        patient_name = report.get('patient_name', '未知')

        # 获取危急类型和描述
        critical_type = report.get('critical_type', '未知')
        critical_description = report.get('critical_description', '')

        # 获取影像所见
        findings = report.get('findings', '')

        # 获取科室能力等级
        dept_capability = dept_config.get_capability(department)
        dept_capability_level = dept_capability.capability_level

        # 构建漏传记录
        processing_time = tw_result.processing_time

        escalation = EscalationRecord(
            report_id=report_id,
            patient_id=patient_id,
            patient_name=patient_name,
            report_time=report_time,
            critical_type=critical_type,
            critical_description=critical_description,
            processing_time=processing_time,
            time_diff_minutes=time_diff,
            risk_level=risk_level,
            department=department,
            findings=findings,
            is_true_escalation=adjustment_info['is_true_escalation'],
            risk_adjustment_reason=adjustment_info['adjustment_reason'],
            dept_capability_level=dept_capability_level,
        )

        escalations.append(escalation)

    # 按风险等级和超时时长排序（高危优先，然后按超时时长降序）
    risk_order = {'high': 0, 'medium': 1, 'low': 2, 'none': 3}
    escalations.sort(key=lambda x: (
        risk_order.get(x.risk_level, 3),
        -(x.time_diff_minutes or 0)
    ))

    return escalations


def get_escalation_summary(escalations: list[EscalationRecord]) -> dict:
    """获取漏传汇总统计

    Args:
        escalations: 漏传记录列表

    Returns:
        dict: 汇总统计
    """
    total = len(escalations)

    # 按风险等级统计
    high_count = sum(1 for e in escalations if e.risk_level == 'high')
    medium_count = sum(1 for e in escalations if e.risk_level == 'medium')
    low_count = sum(1 for e in escalations if e.risk_level == 'low')

    # 按科室统计
    dept_stats = {}
    for e in escalations:
        dept = e.department or '未知科室'
        if dept not in dept_stats:
            dept_stats[dept] = {'total': 0, 'high': 0, 'medium': 0, 'low': 0}
        dept_stats[dept]['total'] += 1
        if e.risk_level == 'high':
            dept_stats[dept]['high'] += 1
        elif e.risk_level == 'medium':
            dept_stats[dept]['medium'] += 1
        else:
            dept_stats[dept]['low'] += 1

    # 按危急类型统计
    type_stats = {}
    for e in escalations:
        ct = e.critical_type or '未知类型'
        if ct not in type_stats:
            type_stats[ct] = 0
        type_stats[ct] += 1

    # 平均超时时长
    time_diffs = [e.time_diff_minutes for e in escalations if e.time_diff_minutes is not None]
    avg_time_diff = sum(time_diffs) / len(time_diffs) if time_diffs else 0

    return {
        'total': total,
        'high_risk': high_count,
        'medium_risk': medium_count,
        'low_risk': low_count,
        'department_stats': dept_stats,
        'type_stats': type_stats,
        'avg_time_diff_minutes': round(avg_time_diff, 2),
    }
