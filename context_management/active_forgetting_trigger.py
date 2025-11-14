"""
主动遗忘触发器
负责监控系统状态和上下文变化，在特定条件下主动触发遗忘机制
"""

import time
import gc
from typing import List, Dict, Any, Callable


class ActiveForgettingTrigger:
    """
    主动遗忘触发器类
    监控系统状态和上下文变化，触发遗忘决策
    """
    
    def __init__(self, 
                 context_length_threshold: int = 200,
                 time_interval_threshold: int = 300,  # 5分钟
                 intent_change_threshold: float = 0.7,
                 memory_pressure_threshold: float = 0.8,
                 custom_triggers: List[Callable] = None):
        """
        初始化主动遗忘触发器
        
        Args:
            context_length_threshold: 上下文长度触发阈值
            time_interval_threshold: 时间间隔触发阈值（秒）
            intent_change_threshold: 意图变化触发阈值（相似度低于此值认为意图切换）
            memory_pressure_threshold: 内存压力触发阈值
            custom_triggers: 自定义触发函数列表
        """
        self.context_length_threshold = context_length_threshold
        self.time_interval_threshold = time_interval_threshold
        self.intent_change_threshold = intent_change_threshold
        self.memory_pressure_threshold = memory_pressure_threshold
        self.custom_triggers = custom_triggers or []
        
        # 记录上次触发时间和上下文状态
        self.last_trigger_time = time.time()
        self.last_intent = None
        self.last_context_length = 0
    
    def should_trigger_forgetting(self, context_items: List[Dict[str, Any]], 
                                 current_intent: str, 
                                 current_time: float = None) -> Dict[str, Any]:
        """
        判断是否应该触发遗忘
        
        Args:
            context_items: 当前上下文项列表
            current_intent: 当前业务意图
            current_time: 当前时间戳
            
        Returns:
            包含触发决定和触发原因的字典
        """
        if current_time is None:
            current_time = time.time()
        
        # 初始化触发标志和原因
        should_trigger = False
        trigger_reasons = []
        
        # 1. 上下文长度触发
        if len(context_items) >= self.context_length_threshold:
            should_trigger = True
            trigger_reasons.append({
                "type": "length",
                "current": len(context_items),
                "threshold": self.context_length_threshold,
                "message": f"上下文长度({len(context_items)})超过阈值({self.context_length_threshold})"
            })
        
        # 2. 时间间隔触发
        time_since_last_trigger = current_time - self.last_trigger_time
        if time_since_last_trigger >= self.time_interval_threshold:
            should_trigger = True
            trigger_reasons.append({
                "type": "time",
                "elapsed": time_since_last_trigger,
                "threshold": self.time_interval_threshold,
                "message": f"距离上次触发已超过{time_since_last_trigger:.2f}秒"
            })
        
        # 3. 意图切换触发
        if self.last_intent and current_intent:
            # 简化的意图相似度计算（实际应用中可能使用更复杂的方法）
            intent_similarity = self._calculate_intent_similarity(self.last_intent, current_intent)
            if intent_similarity < self.intent_change_threshold:
                should_trigger = True
                trigger_reasons.append({
                    "type": "intent_change",
                    "similarity": intent_similarity,
                    "threshold": self.intent_change_threshold,
                    "message": f"意图发生显著变化，相似度({intent_similarity:.2f})低于阈值"
                })
        
        # 4. 内存压力触发
        memory_pressure = self._calculate_memory_pressure()
        if memory_pressure >= self.memory_pressure_threshold:
            should_trigger = True
            trigger_reasons.append({
                "type": "memory_pressure",
                "pressure": memory_pressure,
                "threshold": self.memory_pressure_threshold,
                "message": f"系统内存压力过高({memory_pressure:.2f})"
            })
        
        # 5. 上下文增长率触发
        if self.last_context_length > 0:
            growth_rate = (len(context_items) - self.last_context_length) / max(1, self.last_context_length)
            if growth_rate > 0.5:  # 增长率超过50%
                should_trigger = True
                trigger_reasons.append({
                    "type": "growth_rate",
                    "rate": growth_rate,
                    "message": f"上下文增长速率过快({growth_rate:.2%})"
                })
        
        # 6. 执行自定义触发函数
        for trigger_func in self.custom_triggers:
            try:
                trigger_result = trigger_func(context_items, current_intent, current_time)
                if trigger_result["should_trigger"]:
                    should_trigger = True
                    trigger_reasons.append(trigger_result.get("reason", {}))
            except Exception as e:
                print(f"自定义触发函数执行错误: {e}")
        
        # 更新状态
        if should_trigger:
            self.last_trigger_time = current_time
            self.last_intent = current_intent
        
        self.last_context_length = len(context_items)
        
        return {
            "should_trigger": should_trigger,
            "reasons": trigger_reasons,
            "context_length": len(context_items),
            "time_since_last_trigger": time_since_last_trigger
        }
    
    def _calculate_intent_similarity(self, intent1: str, intent2: str) -> float:
        """
        计算两个意图之间的相似度
        
        Args:
            intent1: 第一个意图
            intent2: 第二个意图
            
        Returns:
            相似度得分（0-1之间）
        """
        # 简化实现：使用关键词匹配和编辑距离
        # 实际应用中可能使用更复杂的语义相似度算法
        
        # 提取关键词
        keywords1 = set(intent1.lower().split())
        keywords2 = set(intent2.lower().split())
        
        # 计算共同关键词比例
        if not keywords1 or not keywords2:
            return 0.0
            
        common_keywords = keywords1.intersection(keywords2)
        similarity = len(common_keywords) / max(len(keywords1), len(keywords2))
        
        return similarity
    
    def _calculate_memory_pressure(self) -> float:
        """
        计算系统内存压力
        
        Returns:
            内存压力值（0-1之间）
        """
        # 简化实现：执行垃圾回收并返回一个估计值
        # 实际应用中应该使用系统API获取真实内存使用情况
        gc.collect()
        
        # 这里返回一个模拟值，实际应用中应该替换为真实计算
        return 0.3  # 示例值
    
    def reset_trigger_state(self):
        """
        重置触发器状态
        """
        self.last_trigger_time = time.time()
        self.last_context_length = 0
        self.last_intent = None