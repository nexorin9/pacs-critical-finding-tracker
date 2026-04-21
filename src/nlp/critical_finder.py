"""
正则规则 + 分类逻辑：识别放射科报告中的危急表述
"""
import re
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass

from .critical_terms import CRITICAL_TERMS, get_weight


@dataclass
class CriticalExtractionResult:
    """NLP 抽取结果"""
    report_id: str
    is_critical: bool
    critical_type: Optional[str]
    confidence: float
    matched_terms: List[str]


class CriticalFinder:
    """危急表述抽取引擎"""

    def __init__(self):
        # 构建正则模式：支持全角/半角括号变体
        self.patterns = self._build_patterns()

    def _build_patterns(self) -> List[re.Pattern]:
        """构建所有危急表述的正则模式"""
        patterns = []
        for term in CRITICAL_TERMS:
            # 匹配【危急】标头 + 术语，或纯术语
            # 支持全角括号【】和半角括号[]
            p = re.compile(
                rf'(?:【危急】|【危急值】|\[危急\]|\[危急值\])?{re.escape(term)}',
                re.IGNORECASE
            )
            patterns.append((term, p))
        return patterns

    def extract(self, report_id: str, findings: str) -> CriticalExtractionResult:
        """
        从报告文本中抽取危急表述

        Args:
            report_id: 报告ID
            findings: 报告描述文本

        Returns:
            CriticalExtractionResult: 抽取结果
        """
        matched_terms = []
        max_weight = 0.0

        for term, pattern in self.patterns:
            if pattern.search(findings):
                matched_terms.append(term)
                weight = get_weight(term)
                if weight > max_weight:
                    max_weight = weight

        is_critical = len(matched_terms) > 0
        # 取最高权重的术语作为类型
        critical_type = matched_terms[0] if matched_terms else None
        # 置信度：在权重基础上，加上上下文加分
        confidence = max_weight if is_critical else 0.0

        return CriticalExtractionResult(
            report_id=report_id,
            is_critical=is_critical,
            critical_type=critical_type,
            confidence=round(confidence, 4),
            matched_terms=matched_terms,
        )

    def extract_batch(self, reports: List[Dict]) -> List[CriticalExtractionResult]:
        """
        批量处理报告

        Args:
            reports: 报告字典列表，每个包含 report_id 和 findings 字段

        Returns:
            List[CriticalExtractionResult]: 批量抽取结果
        """
        results = []
        for report in reports:
            result = self.extract(
                report_id=report.get('report_id', ''),
                findings=report.get('findings', '')
            )
            results.append(result)
        return results


def create_finder() -> CriticalFinder:
    """工厂方法：创建抽取引擎实例"""
    return CriticalFinder()


def find_critical_findings(reports: List[Dict]) -> List[Dict]:
    """
    对报告列表进行危急表述抽取，返回增强后的报告列表

    Args:
        reports: 原始报告字典列表

    Returns:
        List[Dict]: 每条报告增加 is_critical, critical_type, confidence, matched_terms 字段
    """
    finder = CriticalFinder()
    results = finder.extract_batch(reports)

    # 将结果合并回报告
    report_id_to_result = {r.report_id: r for r in results}

    enhanced_reports = []
    for report in reports:
        report_id = report.get('report_id', '')
        result = report_id_to_result.get(report_id)

        if result:
            report['is_critical'] = result.is_critical
            report['critical_type'] = result.critical_type
            report['confidence'] = result.confidence
            report['matched_terms'] = result.matched_terms
        else:
            report['is_critical'] = False
            report['critical_type'] = None
            report['confidence'] = 0.0
            report['matched_terms'] = []

        enhanced_reports.append(report)

    return enhanced_reports
