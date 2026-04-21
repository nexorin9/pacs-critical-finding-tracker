"""
HIS处理记录数据模型 + 模拟数据生成器
"""

import json
import random
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from typing import List, Optional


@dataclass
class HisProcessing:
    """HIS处理记录数据模型"""
    processing_id: str       # 处理记录ID，如 "PRC20260421001"
    report_id: str           # 对应报告ID
    dept_code: str           # 处理科室编码
    dept_name: str           # 处理科室名称
    handler: str             # 处理人
    processing_time: str     # 处理时间（ISO格式）
    processing_method: str   # 处理方式：口头/书面/会诊/手术
    status: str              # 处理状态：已处理/处理中/未处理


# 科室配置（模拟放射科危急值常转的临床科室）
DEPARTMENTS = [
    ("D001", "急诊科"),
    ("D002", "呼吸内科"),
    ("D003", "心血管内科"),
    ("D004", "神经内科"),
    ("D005", "重症医学科"),
    ("D006", "胸外科"),
    ("D007", "血管外科"),
    ("D008", "普通外科"),
]

PROCESSING_METHODS = ["口头通知", "书面通知", "电话通知", "会诊", "急诊手术", "转科"]
PATIENT_NAMES = [
    "张三", "李四", "王五", "赵六", "孙七", "周八", "吴九", "郑十",
    "陈一", "刘二", "杨五", "黄六", "林七", "马八", "徐九", "许十",
]


def generate_processing_id(index: int) -> str:
    """生成处理记录ID"""
    return f"PRC{datetime.now().strftime('%Y%m%d')}{index:05d}"


def generate_processings_for_report(report_id: str, report_time: datetime,
                                    is_critical: bool) -> Optional[HisProcessing]:
    """
    为某条报告生成处理记录
    - 危急报告：70%概率有处理记录（但可能超时），30%概率完全无记录
    - 非危急报告：90%概率有处理记录（但处理可能不及时）
    """
    if is_critical:
        has_processing = random.random() < 0.70  # 70%有处理记录
    else:
        has_processing = random.random() < 0.90  # 90%有处理记录

    if not has_processing:
        return None

    # 生成处理时间（在报告时间之后随机偏移）
    # 危急报告：处理时间可能在5-120分钟之间（有些会超时）
    if is_critical:
        offset_minutes = random.randint(5, 120)
    else:
        offset_minutes = random.randint(30, 180)

    processing_time = report_time + timedelta(minutes=offset_minutes)

    dept_code, dept_name = random.choice(DEPARTMENTS)

    return HisProcessing(
        processing_id=generate_processing_id(random.randint(1, 99999)),
        report_id=report_id,
        dept_code=dept_code,
        dept_name=dept_name,
        handler=random.choice(PATIENT_NAMES),
        processing_time=processing_time.strftime("%Y-%m-%d %H:%M:%S"),
        processing_method=random.choice(PROCESSING_METHODS),
        status="已处理",
    )


def generate_processings(reports: List) -> List[HisProcessing]:
    """从报告列表批量生成HIS处理记录（仅从有处理记录的报告中生成）"""
    processings = []

    for report in reports:
        # 解析报告时间
        try:
            report_time = datetime.strptime(report.report_time, "%Y-%m-%d %H:%M:%S")
        except:
            report_time = datetime.now()

        proc = generate_processings_for_report(
            report.report_id, report_time, report.is_critical
        )
        if proc:
            processings.append(proc)

    return processings


def save_processings(processings: List[HisProcessing], filepath: str) -> None:
    """保存处理记录到JSON文件"""
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump([asdict(p) for p in processings], f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    # 测试
    from radiology_report import generate_reports, RadiologyReport

    reports = generate_reports(10)
    processings = generate_processings(reports)
    print(f"生成了 {len(processings)} 条处理记录")
    for p in processings[:3]:
        print(f"{p.processing_id} | {p.report_id} | {p.dept_name} | {p.processing_time}")