# 财务知识库系统 (Finance Knowledge Base)

## 项目概述

财务知识库系统是一个基于检索增强生成(RAG)技术的智能问答系统，专为金融领域知识管理和智能交互设计。该系统能够处理和存储财务文档，提供精准的知识检索和自然语言问答能力，帮助用户高效获取财务相关信息。系统集成了先进的上下文管理、规则引擎和遗忘机制，提供高质量、高响应速度的财务信息服务。

## 项目简介

本系统集成了先进的自然语言处理技术、向量数据库和大语言模型，构建了一个完整的知识管理和智能交互平台。系统采用模块化设计，各组件之间松耦合，便于扩展和维护。系统不仅支持基础的文档检索和问答功能，还具备智能上下文管理、业务规则处理和智能遗忘机制，能够在复杂的财务场景中提供准确高效的服务。

## 功能特性

- **多格式文档处理**：支持Word、PDF等多种格式文档的解析和加载
- **智能文本清洗与分块**：自动进行文本规范化处理和语义分块，提高检索质量
- **高效向量检索**：使用向量数据库存储和检索文档向量，实现快速相似性搜索
- **RAG增强问答**：结合检索增强生成技术，提供基于知识库内容的精准回答
- **智能路由**：根据用户查询内容自动路由到合适的处理模块
- **自动化知识更新**：支持定时任务自动更新知识库内容
- **用户友好界面**：提供直观的Web交互界面，支持历史对话记录和上下文管理
- **自定义财务词汇处理**：内置财务专业词汇词典，提高金融领域内容处理准确性
- **智能上下文管理**：实现多维度重要性评估和上下文提取，支持复杂对话场景
- **业务规则引擎**：包含专门的财务业务规则，如总分不平分析、异常账号识别等
- **智能遗忘机制**：通过多维度评估自动遗忘低价值信息，平衡信息保留和系统性能

## 技术栈

### 核心技术
- **Python 3.10+**：主要开发语言
- **Flask**：Web框架，提供API接口
- **ChromaDB**：向量数据库，用于存储文档向量
- **BGE Embedding**：文本嵌入模型，生成语义向量
- **DeepSeek LLM**：大语言模型，用于生成回答
- **JavaScript/jQuery**：前端交互逻辑
- **HTML/CSS**：用户界面实现

### 辅助库
- **LangChain**：用于构建LLM应用的框架
- **python-docx**：Word文档处理
- **PyPDF2**：PDF文档处理
- **jieba**：中文分词
- **APScheduler**：定时任务调度
- **MySQL**：关系型数据库，存储元数据

## 核心组件介绍

### 1. 上下文管理系统

上下文管理系统采用分层数据结构，由ContextManager、ImportanceEvaluator、ForgettingDecisionMaker和ActiveForgettingTrigger四个核心模块组成，能够智能管理对话上下文，支持多轮交互。

- **智能重要性评估**：基于实体类型、时间衰减、业务相关性和访问频率计算上下文重要性
- **多维度遗忘触发**：支持上下文长度、时间间隔、意图变化、内存压力等多种触发条件
- **智能遗忘决策**：基于重要性阈值和最大长度限制，保留最重要的上下文信息
- **业务意图感知**：根据当前业务意图动态调整上下文权重

### 2. 规则引擎

规则引擎以混合策略为核心，结合关键词匹配、模板系统和业务规则，实现高效准确的查询处理和路由。

- **TaskRouter**：主要规则处理引擎，负责查询分类和路由决策
- **TemplateMatcher**：模板匹配组件，处理预定义问答模式
- **业务规则配置**：包含总分不平分析、异常账号识别、交易追溯等专业财务规则
- **SQL模板系统**：针对常见财务查询场景的预定义SQL模板

### 3. 知识库与检索引擎

- **多格式文档加载**：支持从多种格式文档中提取信息
- **智能文本处理**：包含清洗、分块等预处理功能
- **向量存储**：高效的向量索引和检索机制
- **RAG增强生成**：结合检索结果和大语言模型生成准确回答

## 安装步骤

### 环境要求
- Python 3.10 或更高版本
- pip 包管理器
- MySQL 数据库（可选，用于元数据存储）

### 安装过程

1. **克隆项目仓库**
   ```bash
   git clone [项目仓库地址]
   cd finance_knowledge_base
   ```

2. **创建虚拟环境（推荐）**
   ```bash
   python -m venv venv
   # Windows
   venv\Scripts\activate
   # Linux/MacOS
   source venv/bin/activate
   ```

3. **安装依赖包**
   ```bash
   pip install -r requirements.txt
   ```

### 配置说明

1. **数据库配置**
   编辑 `config/settings.py` 文件，配置MySQL数据库连接信息：
   ```python
   'database': {
       'host': '125.216.245.40',  # 数据库主机地址
       'port': 3306,              # 数据库端口
       'user': 'your_username',   # 数据库用户名
       'password': 'your_password', # 数据库密码
       'dbname': 'finance_kb'     # 数据库名称
   }
   ```

2. **模型配置**
   根据需要配置嵌入模型和大语言模型参数：
   ```python
   'embedding': {
       'model_name': 'BAAI/bge-large-zh',  # 中文嵌入模型
       'dimension': 1024                   # 嵌入向量维度
   },
   'llm': {
       'model_name': 'deepseek-chat',     # LLM模型名称
       'temperature': 0.7                 # 生成温度参数
   }
   ```

3. **向量数据库配置**
   配置ChromaDB向量数据库参数：
   ```python
   'vector_db': {
       'persist_dir': './vector_db',      # 向量数据库持久化目录
       'collection_name': 'finance_docs'  # 集合名称
   }
   ```

4. **文档存储配置**
   指定文档存储路径：
   ```python
    'data_paths': {
        'documents': './data/finance_docs',  # 文档存储目录
        'models': './models'                 # 模型存储目录
    }
    ```

5. **上下文管理配置**
   在FinanceKnowledgeBase初始化时配置上下文管理参数：
   ```python
   self.context_manager = ContextManager(
       importance_threshold=0.3,
       max_context_length=100,
       context_length_threshold=200,
       time_interval_threshold=300,
       intent_change_threshold=0.7,
       conversation_timeout=3600
   )
   ```

## 使用方法

### 启动系统

1. **初始化知识库**
   首次使用前，需要初始化知识库并导入文档：
   ```bash
   python main.py --init
   ```

2. **启动Web服务**
   ```bash
   python app.py
   ```
   服务启动后，访问 `http://localhost:5000/11.html` 即可使用Web界面。

### Web界面使用

1. **访问界面**：浏览器打开 `http://localhost:5000/11.html`
2. **输入查询**：在聊天输入框中输入您的财务相关问题
3. **查看结果**：系统会显示基于知识库的回答
4. **历史记录**：左侧面板显示历史对话，可点击查看历史记录

### API接口说明

#### 1. 知识库查询接口

**URL**: `/api/query`
**方法**: `POST`
**请求参数**:
```json
{
    "question": "财务问题文本",
    "conversation_id": "可选的对话ID"
}
```
**响应格式**:
```json
{
    "answer": "生成的回答内容",
    "source": "信息来源",
    "conversation_id": "对话ID"
}
```

#### 2. 健康检查接口

**URL**: `/api/health`
**方法**: `GET`
**响应格式**:
```json
{
    "status": "healthy",
    "knowledge_base_initialized": true
}
```

#### 3. 文档导入接口

**URL**: `/api/import_doc`
**方法**: `POST`
**请求参数**: 表单数据，包含文件上传
**响应格式**:
```json
{
    "status": "success",
    "message": "文档导入成功",
    "document_id": "doc_123456"
}
```

### 命令行操作

1. **初始化知识库**
   ```bash
   python main.py --init
   ```

2. **添加文档**
   ```bash
   python main.py --add_doc path/to/document.docx
   ```

3. **更新知识库**
   ```bash
   python main.py --update
   ```

4. **查询测试**
   ```bash
   python main.py --query "您的问题"
   ```

5. **交互式问答**
   ```bash
   python main.py
   ```

## 项目结构

```
finance_knowledge_base/
├── 11.html              # 前端界面文件
├── app.py               # Flask应用入口
├── main.py              # 主程序入口
├── agents/              # 智能体模块
│   ├── agent_manager.py # 智能体管理器
│   ├── rag_agent.py     # RAG智能体
│   ├── task_router.py   # 任务路由器
│   ├── template_matcher.py # 模板匹配器
│   └── ...              # 其他智能体组件
├── classification/      # 文本分类模块
│   ├── text_classifier.py # 文本分类器
│   └── models/          # 分类模型
├── config/              # 配置文件
│   └── settings.py      # 系统配置
├── context_management/  # 上下文管理模块
│   ├── context_manager.py # 上下文管理器
│   ├── importance_evaluator.py # 重要性评估器
│   ├── forgetting_decision_maker.py # 遗忘决策器
│   └── active_forgetting_trigger.py # 主动遗忘触发器
├── data/                # 数据目录
│   └── finance_docs/    # 财务文档存储
├── data_processing/     # 数据处理模块
│   ├── document_loader.py # 文档加载器
│   ├── text_cleaner.py  # 文本清洗器
│   └── chunk_splitter.py # 文本分块器
├── embedding/           # 嵌入模块
│   ├── embedding_model.py # 嵌入模型
│   └── vector_store.py  # 向量存储
├── knowledge_base/      # 知识库模块
│   ├── knowledge_manager.py # 知识管理器
│   └── update_scheduler.py # 更新调度器
├── retrieval/           # 检索模块
│   └── rag_engine.py    # RAG检索引擎
├── vector_db/           # 向量数据库
└── requirements.txt     # 依赖包列表
```

## 维护指南

### 知识库更新

1. **手动更新**
   ```bash
   python main.py --update
   ```

2. **自动更新配置**
   编辑 `knowledge_base/update_scheduler.py` 文件配置定时更新任务：
   ```python
   # 配置定时任务，每天凌晨2点更新
   scheduler.add_job(
       func=self.update_knowledge_base,
       trigger="cron",
       hour=2,
       minute=0,
       id="daily_update"
   )
   ```

### 日志管理

系统日志位于 `logs/` 目录，定期检查日志文件以监控系统运行状态：
- `app.log`: Web应用日志
- `kb_update.log`: 知识库更新日志
- `error.log`: 错误日志

### 性能优化建议

1. **向量数据库优化**
   - 定期检查并清理无效向量数据
   - 根据数据量调整向量索引参数

2. **上下文管理优化**
   - 根据业务需求调整重要性阈值和最大上下文长度
   - 监控上下文遗忘触发频率，适时调整触发参数
   - 为不同业务场景配置不同的实体类型权重

3. **缓存设置**
   - 启用 `retrieval/cache_manager.py` 中的缓存功能
   - 配置合理的缓存过期时间

4. **并发处理**
   - 对于高并发场景，考虑使用Gunicorn或uWSGI部署
   - 调整Flask应用的线程池大小

## 故障排除

### 常见问题

1. **启动失败**
   - 检查Python版本是否为3.10或更高
   - 确认所有依赖包已正确安装
   - 查看错误日志获取详细信息

2. **知识库查询无结果**
   - 确认知识库已初始化并包含文档
   - 检查查询文本是否符合预期
   - 验证向量数据库连接状态

3. **上下文管理问题**
   - 检查重要信息被遗忘：降低importance_threshold值
   - 上下文过大：降低context_length_threshold
   - 遗忘操作频繁：增加time_interval_threshold

4. **规则引擎问题**
   - 规则匹配失败：检查关键词设置和模板正则表达式
   - SQL生成错误：验证数据库模式配置和表关系定义

5. **文档导入失败**
   - 确认文档格式受支持
   - 检查文件大小是否超限
   - 查看文档加载日志获取错误详情

6. **API接口调用错误**
   - 验证请求参数格式是否正确
   - 检查服务是否正常运行
   - 确认网络连接正常

### 联系方式

如有任何问题或建议，请通过以下方式联系项目维护者：
- 项目邮箱：[17806682007@139.com]
- GitHub Issues：[项目GitHub仓库地址]/issues
