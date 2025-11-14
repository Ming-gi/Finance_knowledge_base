# finance_knowledge_base/classification/__init__.py
"""
文本分类模块
负责文档内容分类和模型训练
"""

from .text_classifier import TextClassifier
from .model_trainer import ModelTrainer
from .text_classifier import generate_training_data

__all__ = [
    'TextClassifier',
    'ModelTrainer',
    'generate_training_data',
]