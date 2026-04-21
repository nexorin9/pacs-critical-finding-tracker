"""
测试结果缓存功能
"""

import pytest
import json
import tempfile
import os
from pathlib import Path

from src.cache import CacheManager, get_cache, clear_all_cache


class TestCacheManager:
    """缓存管理器测试"""

    def setup_method(self):
        """每个测试前创建临时缓存目录"""
        self.temp_dir = tempfile.mkdtemp()
        self.cache = CacheManager(cache_dir=self.temp_dir, ttl_hours=24)

    def test_cache_save_and_retrieve(self):
        """测试缓存保存和获取"""
        # 创建测试数据
        result = {
            "total_reports": 100,
            "critical_count": 10,
            "escalations": [{"report_id": "R001", "risk_level": "high"}]
        }

        # 创建临时报告文件
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump([{"report_id": "R001"}], f)
            report_path = f.name

        try:
            # 保存缓存
            self.cache.set(report_path, None, 30, result)

            # 读取缓存
            cached = self.cache.get(report_path, None, 30)
            assert cached is not None
            assert cached['result']['total_reports'] == 100
            assert cached['result']['critical_count'] == 10
            assert len(cached['result']['escalations']) == 1

        finally:
            os.unlink(report_path)

    def test_cache_miss(self):
        """测试缓存未命中"""
        cached = self.cache.get("nonexistent_file.json", None, 30)
        assert cached is None

    def test_cache_threshold_mismatch(self):
        """测试阈值不同时缓存失效"""
        result = {"total_reports": 100}

        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump([{"report_id": "R001"}], f)
            report_path = f.name

        try:
            # 保存时阈值为30
            self.cache.set(report_path, None, 30, result)

            # 读取时阈值为60，应该返回None
            cached = self.cache.get(report_path, None, 60)
            assert cached is None

        finally:
            os.unlink(report_path)

    def test_clear_cache(self):
        """测试清除缓存"""
        result = {"total_reports": 100}

        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump([{"report_id": "R001"}], f)
            report_path = f.name

        try:
            self.cache.set(report_path, None, 30, result)
            count = self.cache.clear()
            assert count == 1

            # 验证缓存已清除
            cached = self.cache.get(report_path, None, 30)
            assert cached is None

        finally:
            os.unlink(report_path)

    def test_cache_stats(self):
        """测试缓存统计"""
        result = {"total_reports": 100}

        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump([{"report_id": "R001"}], f)
            report_path = f.name

        try:
            self.cache.set(report_path, None, 30, result)
            stats = self.cache.get_cache_stats()

            assert stats['total'] == 1
            assert stats['valid'] == 1
            assert stats['expired'] == 0

        finally:
            os.unlink(report_path)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
