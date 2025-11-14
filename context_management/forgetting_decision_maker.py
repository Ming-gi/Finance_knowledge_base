"""
遗忘决策器
负责根据上下文信息的重要性评估结果，决定哪些信息需要保留，哪些需要遗忘
"""

import time
from typing import List, Dict, Any

from .importance_evaluator import ImportanceEvaluator


class ForgettingDecisionMaker:
    """
    决定上下文遗忘策略的类
    根据重要性阈值和长度限制做出遗忘决策
    """
    
    def __init__(self, importance_threshold: float = 0.3, max_context_length: int = 100):
        """
        初始化遗忘决策器
        
        Args:
            importance_threshold: 重要性阈值，低于此值的信息可能被遗忘
            max_context_length: 最大上下文长度限制
        """
        self.importance_threshold = importance_threshold  # 重要性阈值
        self.max_context_length = max_context_length      # 最大上下文长度
    
    def make_decision(self, context_items: List[Dict[str, Any]], current_intent: str, current_time: float = None) -> Dict[str, Any]:
        """
        决定哪些上下文项需要被遗忘
        
        Args:
            context_items: 上下文项列表
            current_intent: 当前业务意图
            current_time: 当前时间戳，默认使用系统当前时间
            
        Returns:
            包含保留项和遗忘项的决策结果
        """
        # 获取当前时间
        if current_time is None:
            current_time = time.time()
        
        # 1. 首先评估所有上下文项的重要性
        importance_evaluator = ImportanceEvaluator()
        for item in context_items:
            importance_evaluator.evaluate_importance(item, current_intent, current_time)
        
        # 2. 按重要性分数排序
        sorted_items = sorted(
            context_items, 
            key=lambda x: x.get("importance_score", 0), 
            reverse=True
        )
        
        # 3. 确定需要保留的上下文项
        items_to_keep = []
        items_to_forget = []
        
        # 3.1 保留重要性高于阈值的项
        for item in sorted_items:
            if item.get("importance_score", 0) >= self.importance_threshold:
                items_to_keep.append(item)
            else:
                items_to_forget.append(item)
        
        # 3.2 如果保留的项仍超过最大长度限制，保留最重要的部分
        if len(items_to_keep) > self.max_context_length:
            # 计算需要额外遗忘的数量
            extra_to_forget = len(items_to_keep) - self.max_context_length
            # 将最不重要的部分移到遗忘列表
            items_to_forget.extend(items_to_keep[-extra_to_forget:])
            items_to_keep = items_to_keep[:self.max_context_length]
        
        # 4. 应用特殊保留规则（例如保留最近的一些上下文）
        items_to_keep = self._apply_special_rules(items_to_keep, items_to_forget, current_time)
        
        return {
            "keep": items_to_keep,
            "forget": items_to_forget,
            "total_kept": len(items_to_keep),
            "total_forgotten": len(items_to_forget)
        }
    
    def _apply_special_rules(self, items_to_keep: List[Dict[str, Any]], 
                           items_to_forget: List[Dict[str, Any]], 
                           current_time: float) -> List[Dict[str, Any]]:
        """
        应用特殊保留规则
        
        Args:
            items_to_keep: 计划保留的上下文项
            items_to_forget: 计划遗忘的上下文项
            current_time: 当前时间戳
            
        Returns:
            调整后的保留项列表
        """
        # 例如：保留最近5分钟内的所有上下文
        recent_threshold = current_time - 300  # 5分钟
        
        # 检查被标记为遗忘的项中是否有最近的上下文
        recent_items_in_forget = [
            item for item in items_to_forget 
            if item.get("timestamp", 0) >= recent_threshold
        ]
        
        # 将最近的上下文添加回保留列表
        for item in recent_items_in_forget:
            items_to_keep.append(item)
            items_to_forget.remove(item)
        
        # 去重
        unique_items = []
        seen_ids = set()
        for item in items_to_keep:
            item_id = item.get("id", str(item))
            if item_id not in seen_ids:
                seen_ids.add(item_id)
                unique_items.append(item)
        
        return unique_items