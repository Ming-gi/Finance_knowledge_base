"""
上下文管理模块
负责实现智能上下文遗忘机制，根据信息重要性、时间衰减和业务相关性等因素，
自动识别并遗忘不再需要的上下文信息，优化系统性能的同时保持对话连贯性。
"""

from .importance_evaluator import ImportanceEvaluator
from .forgetting_decision_maker import ForgettingDecisionMaker
from .active_forgetting_trigger import ActiveForgettingTrigger
from .context_manager import ContextManager

__all__ = [
    'ImportanceEvaluator',
    'ForgettingDecisionMaker',
    'ActiveForgettingTrigger',
    'ContextManager'
]