"""
危急表述关键词库 + 权重配置
支持从 YAML 文件加载配置
"""
import os
import yaml
from typing import Dict, List, Optional

# 默认危急表述关键词库
DEFAULT_CRITICAL_TERMS = [
    "肺栓塞", "肺梗死", "主动脉夹层", "张力性气胸", "心包填塞",
    "脑疝", "腹腔出血", "椎管内出血", "急性心肌梗死", "急性脑梗死",
    "大量出血", "器官破裂", "空气栓塞", "羊水栓塞", "过敏性休克",
]

# 默认权重配置
DEFAULT_WEIGHTS = {
    "肺栓塞": 1.0,
    "肺梗死": 0.9,
    "主动脉夹层": 1.0,
    "张力性气胸": 1.0,
    "心包填塞": 1.0,
    "脑疝": 1.0,
    "腹腔出血": 0.95,
    "椎管内出血": 0.95,
    "急性心肌梗死": 1.0,
    "急性脑梗死": 0.9,
    "大量出血": 0.85,
    "器官破裂": 1.0,
    "空气栓塞": 1.0,
    "羊水栓塞": 1.0,
    "过敏性休克": 0.9,
}

# 默认时间窗口配置（分钟）
DEFAULT_TIME_WINDOWS = {
    "肺栓塞": 30,
    "肺梗死": 30,
    "主动脉夹层": 15,
    "张力性气胸": 15,
    "心包填塞": 15,
    "脑疝": 15,
    "腹腔出血": 30,
    "椎管内出血": 30,
    "急性心肌梗死": 30,
    "急性脑梗死": 45,
    "大量出血": 30,
    "器官破裂": 15,
    "空气栓塞": 15,
    "羊水栓塞": 15,
    "过敏性休克": 15,
}

# 默认权重
DEFAULT_WEIGHT = 0.8
# 默认全局时间窗口
DEFAULT_GLOBAL_TIME_WINDOW = 30

# 配置缓存
_config: Optional[Dict] = None


def load_config_from_yaml(config_path: str = None) -> Dict:
    """
    从 YAML 文件加载配置

    Args:
        config_path: 配置文件路径，默认使用 data/critical_terms.yaml

    Returns:
        Dict: 配置字典
    """
    global _config

    if _config is not None:
        return _config

    if config_path is None:
        # 查找项目根目录
        current_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
        config_path = os.path.join(current_dir, 'data', 'critical_terms.yaml')

    if not os.path.exists(config_path):
        # 使用默认配置
        return {
            'critical_terms': [{'term': t, 'weight': DEFAULT_WEIGHTS.get(t, DEFAULT_WEIGHT)}
                              for t in DEFAULT_CRITICAL_TERMS],
            'default_weight': DEFAULT_WEIGHT,
            'default_time_window_minutes': DEFAULT_GLOBAL_TIME_WINDOW,
        }

    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            _config = yaml.safe_load(f)
        return _config
    except Exception as e:
        print(f"Warning: Failed to load YAML config: {e}, using defaults")
        return {
            'critical_terms': [{'term': t, 'weight': DEFAULT_WEIGHTS.get(t, DEFAULT_WEIGHT)}
                              for t in DEFAULT_CRITICAL_TERMS],
            'default_weight': DEFAULT_WEIGHT,
            'default_time_window_minutes': DEFAULT_GLOBAL_TIME_WINDOW,
        }


def get_critical_terms() -> List[str]:
    """获取危急术语列表"""
    config = load_config_from_yaml()
    return [item['term'] for item in config.get('critical_terms', [])]


def get_weights() -> Dict[str, float]:
    """获取权重配置字典"""
    config = load_config_from_yaml()
    weights = {}
    for item in config.get('critical_terms', []):
        weights[item['term']] = item.get('weight', DEFAULT_WEIGHT)
    return weights


def get_time_windows() -> Dict[str, int]:
    """获取时间窗口配置字典"""
    config = load_config_from_yaml()
    time_windows = {}
    for item in config.get('critical_terms', []):
        time_windows[item['term']] = item.get('time_window_minutes', DEFAULT_GLOBAL_TIME_WINDOW)
    return time_windows


def get_weight(term: str) -> float:
    """获取术语权重，若未配置则返回默认权重"""
    weights = get_weights()
    return weights.get(term, DEFAULT_WEIGHT)


def get_time_window(term: str) -> int:
    """获取术语的时间窗口（分钟），若未配置则返回全局默认时间窗口"""
    time_windows = get_time_windows()
    return time_windows.get(term, DEFAULT_GLOBAL_TIME_WINDOW)


# 向后兼容：保留 CRITICAL_TERMS 常量（用于初始化）
CRITICAL_TERMS = DEFAULT_CRITICAL_TERMS
CRITICAL_TERM_WEIGHTS = DEFAULT_WEIGHTS


def reload_config():
    """重新加载配置（清除缓存）"""
    global _config
    _config = None
