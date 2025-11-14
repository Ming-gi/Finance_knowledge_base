finance_knowledge_base/
├── retrieval/           # 检索模块
│   ├── rag_engine.py    # RAG检索引擎
│   └── cache_manager.py # 缓存管理器

各文件的简短功能说明：
1. rag_engine.py：基于向量检索和DeepSeek API的RAG检索引擎，提供完整的查询处理流程（检索-构建上下文-生成回答）及备用回答机制。
2. cache_manager.py：基于文件系统的查询结果缓存管理器，支持TTL过期控制、缓存清理和统计功能，使用MD5哈希和pickle序列化存储。