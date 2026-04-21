"""
放射科报告数据模型 + 模拟数据生成器
"""

import json
import random
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from typing import List, Optional, Dict


@dataclass
class RadiologyReport:
    """放射科报告数据模型"""
    report_id: str           # 报告ID，如 "RPT20260421001"
    patient_id: str          # 患者ID，如 "PT001234"
    patient_name: str        # 患者姓名
    report_time: str         # 报告时间（ISO格式）
    imaging_type: str        # 影像类型：CT/MRI/X-ray/DR
    check_part: str          # 检查部位：如 "胸部CTA"、"头颅CT"
    findings: str            # 报告描述文本（可能含危急表述）
    is_critical: bool        # 是否为危急报告
    critical_type: Optional[str] = None  # 危急类型：如 "肺栓塞"
    confidence: Optional[float] = None   # 置信度：0.0-1.0


# 危急表述关键词库（与 NLP 模块共用）
CRITICAL_TERMS = [
    "肺栓塞", "肺梗死", "主动脉夹层", "张力性气胸", "心包填塞",
    "脑疝", "腹腔出血", "椎管内出血", "急性心肌梗死", "急性脑梗死",
    "大量出血", "器官破裂", "空气栓塞", "羊水栓塞", "过敏性休克",
]

# 模拟数据生成参数
IMAGING_TYPES = ["CT", "MRI", "X-ray", "DR", "CTA", "MRA"]
CHECK_PARTS = [
    "胸部", "头颅", "腹部", "盆腔", "颈椎", "胸椎", "腰椎",
    "下肢", "上肢", "头颅CT", "胸部CTA", "腹主动脉CTA",
]
PATIENT_NAMES = [
    "张三", "李四", "王五", "赵六", "孙七", "周八", "吴九", "郑十",
    "陈一", "刘二", "杨五", "黄六", "林七", "马八", "徐九", "许十",
]


def generate_report_id(index: int) -> str:
    """生成报告ID"""
    return f"RPT{datetime.now().strftime('%Y%m%d')}{index:04d}"


def generate_patient_id(index: int) -> str:
    """生成患者ID"""
    return f"PT{index:06d}"


def generate_critical_findings(critical_type_ratios: Dict = None) -> tuple:
    """随机生成一条含/不含危急表述的报告文本

    Args:
        critical_type_ratios: 危急类型比例字典，如 {"肺栓塞": 15, "主动脉夹层": 10}
    """
    critical = random.random() < 0.25  # 约25%为危急报告

    if critical:
        # 如果指定了比例分布，按比例选择危急类型
        if critical_type_ratios:
            # 将比例转换为权重
            total_ratio = sum(critical_type_ratios.values())
            weights = [critical_type_ratios.get(term, 1) for term in CRITICAL_TERMS]
            # 只选择配置中存在的类型
            available_types = [t for t in CRITICAL_TERMS if t in critical_type_ratios]
            if available_types:
                available_weights = [critical_type_ratios.get(t, 1) for t in available_types]
                critical_type = random.choices(available_types, weights=available_weights, k=1)[0]
            else:
                critical_type = random.choice(CRITICAL_TERMS)
        else:
            critical_type = random.choice(CRITICAL_TERMS)
        templates = [
            f"【危急】{critical_type}。患者呼吸困难，动脉血氧下降，需立即处理。",
            f"急诊CT显示：{critical_type}可能性大，建议立即临床会诊。",
            f"影像所见：考虑{critical_type}，建议急诊处理。",
            f"报告结论：{critical_type}待排除，请临床关注。",
            f"【危急值】{critical_type}，请临床迅速处理。",
        ]
        findings = random.choice(templates)
    else:
        critical_type = None
        templates = [
            "影像所见：双肺纹理清晰，未见明显异常密度影。",
            "头颅CT：脑实质内未见出血灶，脑室形态正常。",
            "腹部CT：肝脾形态正常，未见明显异常。",
            "胸部X片：心影正常，双肺纹理清晰。",
            "腰椎MRI：椎间盘未见明显突出，神经根无受压。",
            "影像所见：双侧肺部未见活动性病变。",
            "检查部位未见明显异常，请结合临床。",
        ]
        findings = random.choice(templates)

    return findings, critical, critical_type


def generate_reports(count: int = 200, critical_type_ratios: Dict = None) -> List[RadiologyReport]:
    """生成模拟放射科报告数据

    Args:
        count: 生成报告数量
        critical_type_ratios: 危急类型比例字典，用于控制各类型比例
    """
    reports = []
    base_time = datetime.now() - timedelta(days=30)

    for i in range(1, count + 1):
        # 随机偏移时间（最近30天内）
        offset_hours = random.randint(0, 30 * 24)
        report_time = base_time + timedelta(hours=offset_hours)

        findings, is_critical, critical_type = generate_critical_findings(critical_type_ratios)

        # 生成置信度（危急报告高置信度）
        confidence = None
        if is_critical:
            confidence = round(random.uniform(0.85, 0.99), 2)

        report = RadiologyReport(
            report_id=generate_report_id(i),
            patient_id=generate_patient_id(random.randint(1, count)),
            patient_name=random.choice(PATIENT_NAMES),
            report_time=report_time.strftime("%Y-%m-%d %H:%M:%S"),
            imaging_type=random.choice(IMAGING_TYPES),
            check_part=random.choice(CHECK_PARTS),
            findings=findings,
            is_critical=is_critical,
            critical_type=critical_type,
            confidence=confidence,
        )
        reports.append(report)

    return reports


def save_reports(reports: List[RadiologyReport], filepath: str) -> None:
    """保存报告到JSON文件"""
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump([asdict(r) for r in reports], f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    # 测试：生成10条样本数据
    reports = generate_reports(10)
    for r in reports:
        print(f"{r.report_id} | {r.patient_name} | {r.report_time} | 危急:{r.is_critical} | {r.findings[:50]}...")