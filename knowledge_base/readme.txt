finance_knowledge_base/
├── knowledge_base/      # 知识库模块
│   ├── knowledge_manager.py # 知识管理器
│   └── update_scheduler.py # 更新调度器

各文件的简短功能说明：
1. knowledge_manager.py：实现了KnowledgeManager类，负责知识库文档的添加、更新和分类管理，集成了向量存储、文本分类和嵌入模型功能。
2. update_scheduler.py：实现了UpdateScheduler类，提供定时任务调度功能，支持知识库的每日更新、每周清理和每月优化等自动化维护操作。