finance_knowledge_base/
├── context_management/  # 上下文管理模块
│   ├── context_manager.py           # 上下文管理器
│   ├── importance_evaluator.py      # 重要性评估器
│   ├── forgetting_decision_maker.py # 遗忘决策器
│   └── active_forgetting_trigger.py # 主动遗忘触发器

各文件的简短功能说明：
1. context_manager.py - 集成重要性评估、遗忘决策和主动触发等组件，提供完整的上下文管理功能。
2. importance_evaluator.py - 基于实体类型、时间衰减、业务相关性等多维度因素计算上下文信息的重要性分数。
3. forgetting_decision_maker.py - 根据重要性阈值和长度限制，决定哪些上下文信息需要保留，哪些需要遗忘。
4. active_forgetting_trigger.py - 监控系统状态和上下文变化，在特定条件下（上下文过长、时间间隔、意图切换等）主动触发遗忘机制。