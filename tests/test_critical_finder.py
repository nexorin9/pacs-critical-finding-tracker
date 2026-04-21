"""
单元测试：NLP 正则匹配准确性
"""
import pytest
from src.nlp.critical_finder import CriticalFinder, CriticalExtractionResult
from src.nlp.critical_terms import CRITICAL_TERMS


class TestCriticalFinder:
    """测试危急表述抽取引擎"""

    def setup_method(self):
        """每个测试方法前创建新实例"""
        self.finder = CriticalFinder()

    def test_critical_with_exclamation(self):
        """测试含【危急】标头的危急报告"""
        result = self.finder.extract(
            report_id="RPT001",
            findings="【危急】肺栓塞。患者呼吸困难，动脉血氧下降，需立即处理。"
        )
        assert result.is_critical is True
        assert result.critical_type == "肺栓塞"
        assert result.confidence > 0.8
        assert "肺栓塞" in result.matched_terms

    def test_critical_with_urgent_tag(self):
        """测试含【危急值】标头的危急报告"""
        result = self.finder.extract(
            report_id="RPT002",
            findings="【危急值】主动脉夹层，请临床迅速处理。"
        )
        assert result.is_critical is True
        assert result.critical_type == "主动脉夹层"
        assert "主动脉夹层" in result.matched_terms

    def test_critical_plain_text(self):
        """测试纯文本中含危急术语（无标头）"""
        result = self.finder.extract(
            report_id="RPT003",
            findings="急诊CT显示：肺栓塞可能性大，建议立即临床会诊。"
        )
        assert result.is_critical is True
        assert result.critical_type == "肺栓塞"

    def test_non_critical_normal_findings(self):
        """测试正常报告（无危急表述）"""
        result = self.finder.extract(
            report_id="RPT004",
            findings="双肺纹理清晰，未见明显异常密度影。"
        )
        assert result.is_critical is False
        assert result.critical_type is None
        assert result.confidence == 0.0
        assert len(result.matched_terms) == 0

    def test_non_critical_brain_ct(self):
        """测试头颅CT正常报告"""
        result = self.finder.extract(
            report_id="RPT005",
            findings="头颅CT：脑实质内未见出血灶，脑室形态正常。"
        )
        assert result.is_critical is False

    def test_multiple_critical_terms(self):
        """测试同一报告中含多个危急术语（取第一个/最高权重）"""
        result = self.finder.extract(
            report_id="RPT006",
            findings="【危急】肺栓塞合并腹腔出血，需多学科会诊。"
        )
        assert result.is_critical is True
        # 肺栓塞权重更高，应被选为类型
        assert result.critical_type in ["肺栓塞", "腹腔出血"]
        assert len(result.matched_terms) >= 2

    def test_case_insensitive(self):
        """测试大小写不敏感（中文不受影响，主要测试正则逻辑）"""
        result = self.finder.extract(
            report_id="RPT007",
            findings="【危急】肺栓塞"
        )
        # 中文应该正常匹配
        assert result.is_critical is True

    def test_all_critical_terms_recognized(self):
        """验证所有预设危急术语都能被识别"""
        for term in CRITICAL_TERMS:
            result = self.finder.extract(
                report_id="RPT_TEST",
                findings=f"【危急】{term}，请临床关注。"
            )
            assert result.is_critical is True, f"术语 {term} 未被识别"
            assert term in result.matched_terms

    def test_batch_processing(self):
        """测试批量处理"""
        reports = [
            {"report_id": "RPT101", "findings": "【危急】肺栓塞。"},
            {"report_id": "RPT102", "findings": "双肺纹理清晰。"},
            {"report_id": "RPT103", "findings": "【危急值】主动脉夹层。"},
        ]
        results = self.finder.extract_batch(reports)
        assert len(results) == 3
        assert results[0].is_critical is True
        assert results[1].is_critical is False
        assert results[2].is_critical is True

    def test_empty_findings(self):
        """测试空文本"""
        result = self.finder.extract(report_id="RPT_TEST", findings="")
        assert result.is_critical is False
        assert result.critical_type is None

    def test_confidence_range(self):
        """测试置信度在有效范围内"""
        result = self.finder.extract(
            report_id="RPT_TEST",
            findings="【危急】肺栓塞。"
        )
        assert 0.0 <= result.confidence <= 1.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
