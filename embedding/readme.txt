finance_knowledge_base/
├── embedding/           # 嵌入模块
│   ├── embedding_model.py # 嵌入模型
│   └── vector_store.py  # 向量存储

各文件的简短功能说明：
1. embedding_model.py：实现了BGEEmbedder类，使用SentenceTransformer加载BGE模型，提供文本编码为向量的功能。
2. vector_store.py：实现了VectorDatabase类，基于ChromaDB构建向量数据库，支持文档添加、相似搜索和数据管理功能。