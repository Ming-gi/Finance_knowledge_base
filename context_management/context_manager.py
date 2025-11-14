"""
上下文管理器
集成所有上下文管理组件，提供完整的上下文管理功能
"""

import time
import uuid
from typing import List, Dict, Any, Optional

from .importance_evaluator import ImportanceEvaluator
from .forgetting_decision_maker import ForgettingDecisionMaker
from .active_forgetting_trigger import ActiveForgettingTrigger


class ContextManager:
    """
    上下文管理器主类
    集成重要性评估、遗忘决策和主动触发等组件，提供完整的上下文管理功能
    """
    
    def __init__(self, 
                 importance_threshold: float = 0.3, 
                 max_context_length: int = 100,
                 context_length_threshold: int = 200,
                 time_interval_threshold: int = 300,
                 intent_change_threshold: float = 0.7,
                 conversation_timeout: int = 3600):
        """
        初始化上下文管理器
        
        Args:
            importance_threshold: 重要性阈值
            max_context_length: 最大上下文长度
            context_length_threshold: 上下文长度触发阈值
            time_interval_threshold: 时间间隔触发阈值
            intent_change_threshold: 意图变化触发阈值
            conversation_timeout: 对话超时时间（秒）
        """
        # 初始化组件
        self.importance_evaluator = ImportanceEvaluator()
        self.forgetting_decision_maker = ForgettingDecisionMaker(
            importance_threshold=importance_threshold,
            max_context_length=max_context_length
        )
        self.active_forgetting_trigger = ActiveForgettingTrigger(
            context_length_threshold=context_length_threshold,
            time_interval_threshold=time_interval_threshold,
            intent_change_threshold=intent_change_threshold
        )
        
        # 配置参数
        self.conversation_timeout = conversation_timeout
        
        # 存储对话上下文
        self.conversations: Dict[str, List[Dict[str, Any]]] = {}
    
    def add_context_item(self, 
                        conversation_id: str, 
                        content: Any, 
                        item_type: str = "message",
                        entity_types: List[str] = None,
                        source: str = None,
                        current_intent: Optional[str] = None) -> Dict[str, Any]:
        """
        添加上下文项
        
        Args:
            conversation_id: 对话ID
            content: 上下文内容
            item_type: 上下文类型（如message, query, response等）
            entity_types: 包含的实体类型列表
            source: 内容来源
            current_intent: 当前业务意图
            
        Returns:
            添加的上下文项
        """
        # 确保对话ID存在
        if conversation_id not in self.conversations:
            self.conversations[conversation_id] = []
        
        # 创建上下文项
        current_time = time.time()
        context_item = {
            "id": str(uuid.uuid4()),
            "content": content,
            "type": item_type,
            "entity_types": entity_types or [],
            "source": source,
            "timestamp": current_time,
            "last_accessed": current_time,
            "access_count": 1
        }
        
        # 评估重要性
        if current_intent:
            self.importance_evaluator.evaluate_importance(
                context_item, 
                current_intent, 
                current_time
            )
        
        # 添加到对话上下文
        self.conversations[conversation_id].append(context_item)
        
        # 检查是否需要触发遗忘
        self._check_and_trigger_forgetting(conversation_id, current_intent)
        
        # 清理超时对话
        self._cleanup_timeout_conversations()
        
        return context_item
    
    def get_context(self, 
                   conversation_id: str, 
                   limit: Optional[int] = None,
                   current_intent: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        获取对话上下文
        
        Args:
            conversation_id: 对话ID
            limit: 返回上下文项的最大数量
            current_intent: 当前业务意图（用于更新重要性）
            
        Returns:
            上下文项列表
        """
        # 检查对话是否存在
        if conversation_id not in self.conversations:
            return []
        
        context_items = self.conversations[conversation_id]
        current_time = time.time()
        
        # 更新访问信息和重要性
        for item in context_items:
            item["last_accessed"] = current_time
            item["access_count"] += 1
            
            if current_intent:
                self.importance_evaluator.evaluate_importance(
                    item, 
                    current_intent, 
                    current_time
                )
        
        # 按时间戳排序
        sorted_items = sorted(
            context_items, 
            key=lambda x: x.get("timestamp", 0)
        )
        
        # 限制返回数量
        if limit and len(sorted_items) > limit:
            # 如果需要限制，优先返回重要性高的项
            sorted_by_importance = sorted(
                sorted_items, 
                key=lambda x: x.get("importance_score", 0), 
                reverse=True
            )[:limit]
            # 然后按时间排序返回
            return sorted(sorted_by_importance, key=lambda x: x.get("timestamp", 0))
        
        return sorted_items
    
    def _check_and_trigger_forgetting(self, 
                                     conversation_id: str,
                                     current_intent: Optional[str] = None):
        """
        检查并触发遗忘机制
        
        Args:
            conversation_id: 对话ID
            current_intent: 当前业务意图
        """
        if conversation_id not in self.conversations:
            return
        
        context_items = self.conversations[conversation_id]
        
        # 检查是否需要触发遗忘
        trigger_result = self.active_forgetting_trigger.should_trigger_forgetting(
            context_items,
            current_intent or "general"
        )
        
        if trigger_result["should_trigger"]:
            # 执行遗忘决策
            decision_result = self.forgetting_decision_maker.make_decision(
                context_items,
                current_intent or "general"
            )
            
            # 更新对话上下文
            self.conversations[conversation_id] = decision_result["keep"]
            
            # 记录遗忘日志
            self._log_forgetting(conversation_id, decision_result, trigger_result["reasons"])
    
    def _cleanup_timeout_conversations(self):
        """
        清理超时的对话
        """
        current_time = time.time()
        expired_ids = []
        
        for conversation_id, context_items in self.conversations.items():
            if context_items:
                # 获取最后一条消息的时间戳
                latest_timestamp = max(item.get("timestamp", 0) for item in context_items)
                if current_time - latest_timestamp > self.conversation_timeout:
                    expired_ids.append(conversation_id)
        
        # 删除超时对话
        for conversation_id in expired_ids:
            print(f"清理超时对话: {conversation_id}")
            del self.conversations[conversation_id]
    
    def _log_forgetting(self, 
                       conversation_id: str, 
                       decision_result: Dict[str, Any],
                       trigger_reasons: List[Dict[str, Any]]):
        """
        记录遗忘操作日志
        
        Args:
            conversation_id: 对话ID
            decision_result: 遗忘决策结果
            trigger_reasons: 触发原因
        """
        # 简单的日志记录，实际应用中可能记录到日志文件或数据库
        print(f"对话 {conversation_id} 触发遗忘: {decision_result['total_forgotten']} 项被遗忘")
        print(f"触发原因: {[reason.get('message', '') for reason in trigger_reasons]}")
    
    def get_conversation_statistics(self, conversation_id: str) -> Dict[str, Any]:
        """
        获取对话统计信息
        
        Args:
            conversation_id: 对话ID
            
        Returns:
            统计信息字典
        """
        if conversation_id not in self.conversations:
            return {"exists": False}
        
        context_items = self.conversations[conversation_id]
        
        # 计算统计信息
        stats = {
            "exists": True,
            "total_items": len(context_items),
            "oldest_timestamp": min(item.get("timestamp", 0) for item in context_items),
            "newest_timestamp": max(item.get("timestamp", 0) for item in context_items),
            "item_types": {}
        }
        
        # 统计各类型的数量
        for item in context_items:
            item_type = item.get("type", "unknown")
            if item_type not in stats["item_types"]:
                stats["item_types"][item_type] = 0
            stats["item_types"][item_type] += 1
        
        # 计算平均重要性分数
        if context_items:
            importance_scores = [item.get("importance_score", 0) for item in context_items]
            stats["avg_importance_score"] = sum(importance_scores) / len(importance_scores)
            stats["max_importance_score"] = max(importance_scores)
            stats["min_importance_score"] = min(importance_scores)
        
        return stats
    
    def clear_conversation(self, conversation_id: str) -> bool:
        """
        清除指定对话的所有上下文
        
        Args:
            conversation_id: 对话ID
            
        Returns:
            是否成功清除
        """
        if conversation_id in self.conversations:
            del self.conversations[conversation_id]
            return True
        return False
    
    def get_all_conversation_ids(self) -> List[str]:
        """
        获取所有对话ID
        
        Returns:
            对话ID列表
        """
        return list(self.conversations.keys())