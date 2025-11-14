# finance_knowledge_base/knowledge_base/__init__.py
"""
知识库核心模块
负责知识管理和更新调度
"""

from .knowledge_manager import KnowledgeManager
from .update_scheduler import UpdateScheduler

__all__ = [
    'KnowledgeManager',
    'UpdateScheduler',
]