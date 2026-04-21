"""
彩色报告生成器 - 使用 colorama 实现彩色 CLI 输出
"""

from colorama import init, Fore, Back, Style
from typing import List, Dict, Union

# 初始化 colorama（Windows 兼容）
init(autoreset=True)


def get_risk_level(e) -> str:
    """获取风险等级，处理 dataclass 或 dict 两种格式"""
    if hasattr(e, 'risk_level'):
        return e.risk_level
    return e.get('risk_level', 'unknown')


def get_report_id(e) -> str:
    if hasattr(e, 'report_id'):
        return e.report_id
    return e.get('report_id', '')


def get_patient_name(e) -> str:
    if hasattr(e, 'patient_name'):
        return e.patient_name
    return e.get('patient_name', '')


def get_critical_type(e) -> str:
    if hasattr(e, 'critical_type'):
        return e.critical_type
    return e.get('critical_type', '')


def get_time_diff(e) -> float:
    if hasattr(e, 'time_diff_minutes'):
        return e.time_diff_minutes
    return e.get('time_diff_minutes', 0)


def get_risk_label(risk_level: str) -> tuple:
    """获取风险等级的中文标签和颜色"""
    if risk_level in ("高危", "high"):
        return "高危", f"{Fore.WHITE}{Back.RED}"
    elif risk_level in ("中危", "medium"):
        return "中危", f"{Fore.BLACK}{Back.YELLOW}"
    elif risk_level in ("低危", "low"):
        return "低危", f"{Fore.BLACK}{Back.GREEN}"
    else:
        return "未知", f"{Fore.WHITE}{Back.WHITE}"


def print_banner():
    """打印系统横幅"""
    banner = f"""
{Fore.CYAN}{'='*60}
{Fore.CYAN}  PACS 危急值追踪系统 - 漏传检测报告
{Style.RESET_ALL}{Fore.CYAN}{'='*60}
    """
    print(banner)


def print_escalation_list(escalations: List):
    """打印漏传清单"""
    if not escalations:
        print(f"{Fore.GREEN}  ✅ 未发现漏传情况，系统运行正常！")
        return

    # 按风险等级排序
    risk_order = {"高危": 0, "high": 0, "中危": 1, "medium": 1, "低危": 2, "low": 2}
    sorted_escalations = sorted(escalations, key=lambda x: risk_order.get(get_risk_level(x), 3))

    print(f"\n{Fore.YELLOW}  漏传清单详情:")
    print(f"{Fore.YELLOW}  {'─'*60}")
    print(f"  {Fore.WHITE}{'报告ID':<16} {'患者':<8} {'危急类型':<10} {'超时':<8} {'风险'}")
    print(f"  {Fore.YELLOW}{'─'*60}")

    for esc in sorted_escalations:
        risk = get_risk_level(esc)
        _, color = get_risk_label(risk)
        risk_display = f"{color} {risk} {Style.RESET_ALL}"

        report_id = get_report_id(esc)[:16]
        patient = get_patient_name(esc)[:8]
        critical_type = get_critical_type(esc)[:10]
        overtime = f"{get_time_diff(esc) or 0}min"

        print(f"  {Fore.CYAN}{report_id:<16} {patient:<8} {critical_type:<10} {overtime:<8} {risk_display}")


def generate_report(escalations: List, reports: List[Dict]):
    """
    生成并打印彩色 CLI 报告

    Args:
        escalations: 漏传记录列表（EscalationRecord 对象列表）
        reports: 原始报告列表（用于统计危急报告数）
    """
    print_banner()

    total_reports = len(reports)
    critical_count = sum(1 for r in reports if r.get('is_critical', False))

    # 计算各风险等级数量
    high = sum(1 for e in escalations if get_risk_level(e) in ("高危", "high"))
    medium = sum(1 for e in escalations if get_risk_level(e) in ("中危", "medium"))
    low = sum(1 for e in escalations if get_risk_level(e) in ("低危", "low"))
    total = len(escalations)

    print(f"\n{Fore.YELLOW}{'─'*60}")
    print(f"{Fore.CYAN}  📊 摘要统计")
    print(f"{Fore.YELLOW}{'─'*60}")
    print(f"  总报告数:     {Fore.WHITE}{total_reports}")
    print(f"  危急报告数:   {Fore.WHITE}{critical_count}")
    print(f"  漏传总数:     {Fore.WHITE}{total}")

    # 颜色化的风险统计
    high_color = Fore.RED if high > 0 else Fore.GREEN
    med_color = Fore.YELLOW if medium > 0 else Fore.GREEN
    low_color = Fore.GREEN

    print(f"    {high_color}🔴 高危: {high}")
    print(f"    {med_color}🟡 中危: {medium}")
    print(f"    {low_color}🟢 低危: {low}")
    print(f"{Fore.YELLOW}{'─'*60}\n")

    print_escalation_list(escalations)

    # 底部提示
    print(f"\n{Fore.CYAN}{'─'*60}")
    if high > 0:
        print(f"{Fore.RED}  ⚠️  发现 {high} 条高危漏传，请立即处理！")
    print(f"{Fore.CYAN}  💡 提示: 使用 --output 参数可导出 JSON 格式报告")
    print(f"{Fore.CYAN}{'─'*60}\n")