"""
信息重要性评估器
负责计算上下文信息的重要性分数，基于实体类型、时间衰减、业务相关性等因素
"""

import time
from typing import Dict, Any, List


class ImportanceEvaluator:
    """
    评估上下文信息重要性的类
    使用多维度因素计算信息重要性分数
    """
    
    def __init__(self, decay_alpha: float = 0.05):
        """
        初始化重要性评估器
        
        Args:
            decay_alpha: 时间衰减系数，默认为0.05
        """
        # 实体类型基础权重配置
        self.base_weights = {
            "account_number": 0.9,
            "transaction_id": 0.85,
            "amount": 0.8,
            "currency": 0.75,
            "debit_credit": 0.7,
            "date": 0.75,
            "subject": 0.8,
            "default": 0.5
        }
        self.decay_alpha = decay_alpha  # 时间衰减系数
    
    def evaluate_importance(self, context_item: Dict[str, Any], current_intent: str, current_time: float = None) -> float:
        """
        评估上下文项的重要性
        
        Args:
            context_item: 上下文项，包含实体类型、内容、时间戳等信息
            current_intent: 当前业务意图
            current_time: 当前时间戳，默认使用系统当前时间
            
        Returns:
            重要性分数，范围0-1
        """
        # 获取当前时间
        if current_time is None:
            current_time = time.time()
        
        # 获取基础权重
        entity_type = context_item.get("entity_type", "default")
        base_weight = self.base_weights.get(entity_type, self.base_weights["default"])
        
        # 计算时间衰减因子
        time_elapsed = current_time - context_item.get("timestamp", current_time)
        time_decay = 1.0 / (1.0 + self.decay_alpha * time_elapsed)
        
        # 计算业务相关因子
        relevance_factor = self._calculate_relevance(context_item, current_intent)
        
        # 计算使用频率因子
        access_count = context_item.get("access_count", 0)
        frequency_factor = min(1.0, 0.5 + 0.1 * access_count)  # 访问次数越多，因子越高
        
        # 计算最终重要性分数
        importance_score = base_weight * time_decay * relevance_factor * frequency_factor
        
        # 更新上下文项的重要性信息
        context_item["importance_score"] = importance_score
        context_item["last_evaluated"] = current_time
        
        return importance_score
    
    def _calculate_relevance(self, context_item: Dict[str, Any], current_intent: str) -> float:
        """
        计算上下文项与当前意图的相关程度
        
        Args:
            context_item: 上下文项
            current_intent: 当前业务意图
            
        Returns:
            相关程度，范围0-1
        """
        # 意图相关性映射
        intent_relevance_map = {
            "查询余额": ["account_number", "currency"],
            "转账": ["account_number", "amount", "currency", "target_account"],
            "查询明细": ["account_number", "date", "transaction_id"],
            "贷款申请": ["amount", "date", "subject"],
            # 更多意图配置...
        }
        
        # 获取当前意图相关的实体类型
        relevant_entity_types = intent_relevance_map.get(current_intent, [])
        item_entity_type = context_item.get("entity_type", "default")
        
        # 如果实体类型在相关列表中，返回高相关性
        if item_entity_type in relevant_entity_types:
            return 0.9
        # 否则根据关键词相似度计算相关性
        else:
            item_content = context_item.get("content", "").lower()
            intent_keywords = self._get_intent_keywords(current_intent)
            
            # 简单关键词匹配计算相关性
            matched_keywords = sum(1 for keyword in intent_keywords if keyword in item_content)
            if intent_keywords:
                return min(0.8, 0.3 + 0.1 * matched_keywords)  # 基础0.3，每匹配一个关键词加0.1，最高0.8
            else:
                return 0.3  # 默认相关性
    
    def _get_intent_keywords(self, intent: str) -> List[str]:
        """
        获取意图相关的关键词列表
        
        Args:
            intent: 业务意图
            
        Returns:
            关键词列表
        """
        # 简化实现，实际系统中可能使用更复杂的关键词提取
        keyword_map = {
            "查询余额": ["余额", "账户", "存款"],
            "转账": ["转账", "汇款", "支付"],
            "查询明细": ["明细", "流水", "交易记录"],
            "贷款申请": ["贷款", "借款", "申请"],
            # 更多意图关键词...
        }
        return keyword_map.get(intent, [])