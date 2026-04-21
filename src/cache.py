"""
结果缓存模块 - 基于文件内容哈希缓存分析结果，避免重复分析相同数据
"""

import json
import hashlib
import logging
from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class CacheManager:
    """缓存管理器"""

    def __init__(self, cache_dir: str = "cache", ttl_hours: int = 24):
        """
        Args:
            cache_dir: 缓存目录
            ttl_hours: 缓存有效期（小时）
        """
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.ttl_hours = ttl_hours

    def _compute_hash(self, file_path: str, processings_path: Optional[str] = None) -> str:
        """
        计算文件内容的 MD5 哈希

        Args:
            file_path: 报告文件路径
            processings_path: 处理记录文件路径

        Returns:
            MD5 哈希字符串
        """
        if not Path(file_path).exists():
            # 文件不存在时返回基于路径的哈希
            hasher = hashlib.md5()
            hasher.update(file_path.encode('utf-8'))
            if processings_path:
                hasher.update(processings_path.encode('utf-8'))
            return hasher.hexdigest()

        hasher = hashlib.md5()

        # 读取报告文件内容
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            hasher.update(content.encode('utf-8'))

        # 如果有处理记录文件，也将其内容纳入哈希
        if processings_path and Path(processings_path).exists():
            with open(processings_path, 'r', encoding='utf-8') as f:
                hasher.update(f.read().encode('utf-8'))

        return hasher.hexdigest()

    def _get_cache_path(self, file_hash: str) -> Path:
        """获取缓存文件路径"""
        return self.cache_dir / f"{file_hash}.json"

    def _is_cache_valid(self, cache_path: Path) -> bool:
        """
        检查缓存是否有效（未过期）

        Args:
            cache_path: 缓存文件路径

        Returns:
            是否有效
        """
        if not cache_path.exists():
            return False

        # 检查文件修改时间
        mtime = datetime.fromtimestamp(cache_path.stat().st_mtime)
        age = datetime.now() - mtime

        if age > timedelta(hours=self.ttl_hours):
            logger.info(f"缓存已过期: {cache_path.name} (年龄: {age})")
            return False

        return True

    def get(
        self,
        report_path: str,
        processings_path: Optional[str] = None,
        threshold_minutes: int = 30
    ) -> Optional[Dict[str, Any]]:
        """
        尝试从缓存获取结果

        Args:
            report_path: 报告文件路径
            processings_path: 处理记录文件路径
            threshold_minutes: 超时阈值

        Returns:
            缓存的分析结果，或 None（缓存不存在或已失效）
        """
        file_hash = self._compute_hash(report_path, processings_path)
        cache_path = self._get_cache_path(file_hash)

        if not self._is_cache_valid(cache_path):
            return None

        try:
            with open(cache_path, 'r', encoding='utf-8') as f:
                cached = json.load(f)

            # 验证 threshold 是否一致
            if cached.get('threshold_minutes') != threshold_minutes:
                logger.debug(f"阈值不一致，跳过缓存: {cache_path.name}")
                return None

            logger.info(f"缓存命中: {Path(report_path).name}")
            return cached

        except (json.JSONDecodeError, IOError) as e:
            logger.warning(f"缓存读取失败: {cache_path.name}, 错误: {e}")
            return None

    def set(
        self,
        report_path: str,
        processings_path: Optional[str],
        threshold_minutes: int,
        result: Dict[str, Any]
    ) -> None:
        """
        保存分析结果到缓存

        Args:
            report_path: 报告文件路径
            processings_path: 处理记录文件路径
            threshold_minutes: 超时阈值
            result: 分析结果
        """
        file_hash = self._compute_hash(report_path, processings_path)
        cache_path = self._get_cache_path(file_hash)

        # 添加元数据
        cache_data = {
            "report_path": report_path,
            "processings_path": processings_path,
            "threshold_minutes": threshold_minutes,
            "cached_at": datetime.now().isoformat(),
            "result": result
        }

        try:
            with open(cache_path, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, ensure_ascii=False, indent=2)
            logger.info(f"结果已缓存: {cache_path.name}")
        except IOError as e:
            logger.warning(f"缓存写入失败: {cache_path.name}, 错误: {e}")

    def clear(self, older_than_hours: Optional[int] = None) -> int:
        """
        清除缓存

        Args:
            older_than_hours: 只清除超过指定小时的缓存，None 表示清除所有

        Returns:
            删除的缓存文件数量
        """
        if not self.cache_dir.exists():
            return 0

        count = 0
        now = datetime.now()

        for cache_file in self.cache_dir.glob("*.json"):
            if older_than_hours is None:
                cache_file.unlink()
                count += 1
            else:
                mtime = datetime.fromtimestamp(cache_file.stat().st_mtime)
                if now - mtime > timedelta(hours=older_than_hours):
                    cache_file.unlink()
                    count += 1

        if count > 0:
            logger.info(f"已清除 {count} 个缓存文件")
        return count

    def get_cache_stats(self) -> Dict[str, Any]:
        """
        获取缓存统计信息

        Returns:
            统计信息字典
        """
        if not self.cache_dir.exists():
            return {"total": 0, "valid": 0, "expired": 0, "total_size_mb": 0}

        total = 0
        valid = 0
        expired = 0
        total_size = 0

        now = datetime.now()

        for cache_file in self.cache_dir.glob("*.json"):
            total += 1
            total_size += cache_file.stat().st_size

            mtime = datetime.fromtimestamp(cache_file.stat().st_mtime)
            if now - mtime > timedelta(hours=self.ttl_hours):
                expired += 1
            else:
                valid += 1

        return {
            "total": total,
            "valid": valid,
            "expired": expired,
            "total_size_mb": round(total_size / (1024 * 1024), 2)
        }


# 全局缓存管理器实例
_default_cache: Optional[CacheManager] = None


def get_cache(cache_dir: str = "cache", ttl_hours: int = 24) -> CacheManager:
    """获取全局缓存管理器实例"""
    global _default_cache
    if _default_cache is None:
        _default_cache = CacheManager(cache_dir, ttl_hours)
    return _default_cache


def clear_all_cache(older_than_hours: Optional[int] = None) -> int:
    """清除所有缓存"""
    return get_cache().clear(older_than_hours)


def get_cache_stats() -> Dict[str, Any]:
    """获取缓存统计"""
    return get_cache().get_cache_stats()