finance_knowledge_base/
├── agents/              # 智能体模块
│   ├── agent_manager.py # 智能体管理器
│   ├── rag_agent.py     # RAG智能体
│   ├── task_router.py   # 任务路由器
│   ├── template_matcher.py # 模板匹配器    
│   ├── smart_router.py  # 智能路由器
└── └── mysql_connector.py  # 数据库连接器

各文件简要说明：
- agent_manager.py ：智能体管理器，负责协调各组件处理用户查询。集成了DeepSeekLLM大语言模型，提供总分不平分析、异常账号识别等业务处理功能，是系统的核心协调模块。
- rag_agent.py ：检索增强生成(RAG)智能体，连接向量数据库和嵌入模型，提供知识库检索功能，用于从文档中查找相关信息来回答用户问题。
- task_router.py ：任务路由器，分析用户查询类型（SQL查询、文档查询等），根据关键词和业务规则将查询路由到合适的处理模块，支持模板匹配和SQL生成。
- template_matcher.py ：模板匹配器，包含预定义的问题-回答模板库，通过正则表达式快速匹配常见问题并返回标准化回答，提高响应效率。
- smart_router.py ：智能路由器，基于大语言模型分析查询意图，识别SQL查询、知识查询、总分不平分析等不同类型，智能路由到相应执行器。
- mysql_connector.py ：数据库连接器，提供MySQL数据库交互功能，包括获取连接、执行查询、获取表结构信息等操作。