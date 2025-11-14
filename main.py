import os
import logging
from typing import Dict
from data_processing.document_loader import MultiFormatLoader
from data_processing.text_cleaner import DataCleaner
from embedding.embedding_model import BGEEmbedder
from embedding.vector_store import VectorDatabase
from classification.text_classifier import TextClassifier
from retrieval.rag_engine import RAGEngine
from knowledge_base.knowledge_manager import KnowledgeManager
from context_management.context_manager import ContextManager

class FinanceKnowledgeBase:
    def __init__(self, config_path="config/settings.py"):
        self.logger = self._setup_logging()
        self.config = self._load_config(config_path)
        
        # 初始化各个模块
        # 初始化文档加载器，PaddleOCR会自动根据系统环境决定是否使用GPU
        self.document_loader = MultiFormatLoader()
        self.data_cleaner = DataCleaner()
        self.embedder = BGEEmbedder(self.config.EMBEDDING_MODEL)
        self.vector_db = VectorDatabase(self.config.VECTOR_DB_DIR)
        self.classifier = TextClassifier()
        self.knowledge_manager = KnowledgeManager(self.vector_db, self.classifier)
        self.rag_engine = RAGEngine(self.vector_db, self.embedder)
        
        # 初始化上下文管理器
        self.context_manager = ContextManager(
            importance_threshold=0.3,
            max_context_length=100,
            context_length_threshold=200,
            time_interval_threshold=300,
            intent_change_threshold=0.7,
            conversation_timeout=3600
        )
        
        # 初始化智能体框架
        try:
            from agents.rag_agent import RAGAgent
            from agents.agent_manager import AgentManager
            
            self.rag_agent = RAGAgent(self.vector_db, self.embedder)
            # 使用配置中的MySQL信息
            mysql_config = self.config.MYSQL_CONFIG.copy()
            
            self.agent_manager = AgentManager(mysql_config, self.rag_agent)
            self.logger.info("智能体框架初始化成功")
        except Exception as e:
            self.logger.error(f"智能体框架初始化失败: {str(e)}")
            self.agent_manager = None
        
    def _setup_logging(self):
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        return logging.getLogger(__name__)
    
    def _load_config(self, config_path):
        # 加载配置文件
        try:
            from config.settings import settings
            return settings
        except ImportError:
            self.logger.error(f"无法导入配置文件: {config_path}")
            raise ImportError(f"请确保配置文件存在且格式正确: {config_path}")
    
    def build_knowledge_base(self, data_directory, overwrite=False):
        """构建初始知识库
        
        Args:
            data_directory: 数据目录路径
            overwrite: 是否覆盖现有知识库，默认为False
        """
        self.logger.info("开始构建财务知识库...")
        
        # 如果需要覆盖现有知识库，先清空向量数据库
        if overwrite:
            self.logger.info("清空现有向量数据库...")
            self.vector_db.clear_database()
        
        # 1. 加载多源数据
        documents = self.document_loader.load_from_directory(data_directory)
        
        # 2. 数据清洗和预处理
        cleaned_docs = self.data_cleaner.clean_documents(documents)
        
        # 3. 文本分块
        chunks = self.data_cleaner.split_documents(cleaned_docs)
        
        # 4. 向量化并存储
        self.knowledge_manager.add_documents(chunks)
        
        self.logger.info(f"知识库构建完成，共处理 {len(chunks)} 个文本块")
    
    def query(self, question, top_k=5):
        """查询知识库"""
        return self.rag_engine.query(question, top_k)
    
    def update_knowledge(self, new_documents):
        """更新知识库"""
        self.knowledge_manager.update_documents(new_documents)
    
    def smart_query(self, question: str, conversation_id: str = None) -> Dict:
        """
        智能查询方法，根据问题类型自动选择合适的数据源
        
        Args:
            question: 用户问题
            conversation_id: 对话ID，用于上下文管理
            
        Returns:
            查询结果
        """
        # 使用默认对话ID如果未提供
        if not conversation_id:
            conversation_id = "default_conversation"
        
        # 获取当前对话的上下文
        context = self.context_manager.get_context(conversation_id)
        
        # 构建包含上下文的问题（如果有上下文）
        enhanced_question = question
        if context:
            # 提取上下文内容
            context_content = "\n".join([f"{item['type']}: {item['content']}" for item in context])
            enhanced_question = f"上下文历史:\n{context_content}\n\n当前问题:{question}"
        
        if self.agent_manager:
            # 将上下文管理器传递给agent_manager
            if hasattr(self.agent_manager, 'set_context_manager'):
                self.agent_manager.set_context_manager(self.context_manager)
            
            # 调用处理查询方法
            result = self.agent_manager.process_query(question, conversation_id)
        else:
            # 如果智能体框架未初始化，回退到普通RAG查询
            self.logger.warning("智能体框架未初始化，使用普通RAG查询")
            result = self.query(enhanced_question)
            result = {
                'question': question,
                'answer': result.get('answer', '无法生成回答'),
                'source': 'RAG知识库（回退模式）',
                'raw_results': result,
                'executor_type': 'rag'
            }
        
        # 更新上下文
        self.context_manager.add_context_item(
            conversation_id=conversation_id,
            content=question,
            item_type="user_query",
            current_intent=self._extract_intent(question)
        )
        
        self.context_manager.add_context_item(
            conversation_id=conversation_id,
            content=result.get('answer', ''),
            item_type="system_response",
            source=result.get('source', ''),
            current_intent=self._extract_intent(question)
        )
        
        return result
    
    def _extract_intent(self, question: str) -> str:
        """
        简单的意图提取方法
        
        Args:
            question: 用户问题
            
        Returns:
            提取的意图
        """
        # 这里实现一个简单的意图提取，实际应用中可能使用更复杂的方法
        # 例如使用分类器或关键词匹配
        if any(keyword in question.lower() for keyword in ['总分不平', '核对']):
            return "balance_verification"
        elif any(keyword in question.lower() for keyword in ['异常', '识别', '账号']):
            return "account_analysis"
        elif any(keyword in question.lower() for keyword in ['交易', '追溯']):
            return "transaction_trace"
        else:
            return "general_query"

def main():
    # 使用示例
    kb = FinanceKnowledgeBase()
    
    # 检查向量数据库是否已存在，存在则跳过构建
    import os
    vector_db_path = kb.config.VECTOR_DB_DIR
    
    # 获取用户输入，判断是否需要重新构建知识库
    if os.path.exists(vector_db_path) and os.listdir(vector_db_path):
        user_input = input("向量数据库已存在，是否重新构建以应用改进的表格读取和验证功能？(y/n): ")
        if user_input.lower() == 'y':
            print("重新构建知识库...")
            kb.build_knowledge_base("data/finance_docs/", overwrite=True)
        else:
            print("跳过构建步骤")
    else:
        print("首次运行，开始构建知识库...")
        kb.build_knowledge_base("data/finance_docs/")
    
    # 查询示例（可选）
    user_input = input("\n是否进行示例查询？(y/n): ")
    if user_input.lower() == 'y':
        # 查询示例
        result = kb.query("允许发生方向有什么备注？") 
        print(result)

def interactive_mode():
    """交互式问答模式"""
    kb = FinanceKnowledgeBase()
    
    print("=== 财务智能问答系统 ===")
    print("注意：请确保已设置环境变量 'DEEPSEEK_API_KEY' 以使用LLM功能")
    print("输入 'exit' 或 'quit' 退出系统")
    print("-" * 50)
    
    while True:
        try:
            user_input = input("\n请输入您的问题: ")
            if user_input.lower() in ['exit', 'quit']:
                print("感谢使用，再见！")
                break
            
            if not user_input.strip():
                continue
            
            print("正在查询...")
            result = kb.smart_query(user_input)
            
            print("\n" + "="*50)
            print(f"问题: {result['question']}")
            print(f"\n回答: {result['answer']}")
            print(f"\n信息来源: {result['source']}")
            print("="*50)
            
        except Exception as e:
            print(f"发生错误: {str(e)}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    # 检查是否需要构建知识库
    kb = FinanceKnowledgeBase()
    vector_db_path = kb.config.VECTOR_DB_DIR
    
    # 获取用户输入，判断是否需要重新构建知识库
    if os.path.exists(vector_db_path) and os.listdir(vector_db_path):
        user_input = input("向量数据库已存在，是否重新构建以应用改进的表格读取和验证功能？(y/n): ")
        if user_input.lower() == 'y':
            print("重新构建知识库...")
            kb.build_knowledge_base("data/finance_docs/", overwrite=True)
        else:
            print("跳过构建步骤")
    else:
        print("首次运行，开始构建知识库...")
        kb.build_knowledge_base("data/finance_docs/")
    
    # 启动交互式问答模式
    interactive_mode()
    