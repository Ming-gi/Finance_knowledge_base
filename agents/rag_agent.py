# agents/rag_agent.py
from typing import Dict, List
import logging
from embedding.embedding_model import BGEEmbedder
from embedding.vector_store import VectorDatabase
from retrieval.rag_engine import RAGEngine

class RAGAgent:
    def __init__(self, vector_db: VectorDatabase, embedder: BGEEmbedder):
        self.vector_db = vector_db
        self.embedder = embedder
        self.rag_engine = RAGEngine(vector_db, embedder)
        self.logger = logging.getLogger(__name__)
    
    def query(self, question: str, top_k: int = 5) -> Dict:
        """查询RAG知识库"""
        self.logger.info(f"执行RAG查询: {question}")
        return self.rag_engine.query(question, top_k)
    
    def get_relevant_docs(self, question: str, top_k: int = 5) -> List[Dict]:
        """获取相关文档"""
        embedding = self.embedder.encode(question)
        return self.vector_db.search(embedding, top_k)