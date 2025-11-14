# finance_knowledge_base/__init__.py
"""
财务知识库系统
基于RAG技术的智能财务知识检索和问答系统
"""

__version__ = "1.0.0"
__author__ = "Finance Knowledge Base Team"
__email__ = "support@finance-kb.com"

from .main import FinanceKnowledgeBase

__all__ = [
    'FinanceKnowledgeBase',
]