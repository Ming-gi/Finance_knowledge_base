# finance_knowledge_base/embedding/__init__.py
"""
向量化模块
负责文本向量化和向量数据库管理
"""

from .embedding_model import BGEEmbedder
from .vector_store import VectorDatabase

__all__ = [
    'BGEEmbedder',
    'VectorDatabase',
]