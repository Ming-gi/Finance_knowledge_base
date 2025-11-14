# agents/__init__.py
from .agent_manager import AgentManager, DeepSeekLLM
from .mysql_connector import MySQLConnector
from .rag_agent import RAGAgent
from .task_router import TaskRouter
from .smart_router import SmartRouter  # 新增

__all__ = [
    'AgentManager',
    'DeepSeekLLM', 
    'MySQLConnector',
    'RAGAgent',
    'TaskRouter',
    'SmartRouter'  # 新增
]