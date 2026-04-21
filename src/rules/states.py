"""状态定义模块

定义报告处理状态：已处理、处理中、未处理
"""


class ProcessingStatus:
    """处理状态枚举"""
    PROCESSED = 'processed'        # 已处理（在时间窗口内完成）
    PROCESSING = 'processing'      # 处理中（超过时间窗口但仍有处理记录）
    UNPROCESSED = 'unprocessed'    # 未处理（没有任何处理记录）


def get_status_label(status: str) -> str:
    """获取状态的中文标签"""
    labels = {
        ProcessingStatus.PROCESSED: '已处理',
        ProcessingStatus.PROCESSING: '处理中',
        ProcessingStatus.UNPROCESSED: '未处理',
    }
    return labels.get(status, '未知')


def get_status_color(status: str) -> str:
    """获取状态的颜色（用于CLI输出）"""
    colors = {
        ProcessingStatus.PROCESSED: 'green',
        ProcessingStatus.PROCESSING: 'yellow',
        ProcessingStatus.UNPROCESSED: 'red',
    }
    return colors.get(status, 'white')