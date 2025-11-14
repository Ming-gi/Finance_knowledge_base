import json
import pandas as pd
from datetime import datetime
from typing import List, Dict
from embedding.embedding_model import BGEEmbedder
from embedding.vector_store import VectorDatabase
from classification.text_classifier import TextClassifier

class KnowledgeManager:
    def __init__(self, vector_db: VectorDatabase, classifier: TextClassifier):
        self.vector_db = vector_db
        self.classifier = classifier
        self.embedder = BGEEmbedder()
        self.update_log = []
    
    def add_documents(self, documents: List[Dict]):
        """添加文档到知识库"""
        # 分类文档
        classified_docs = self._classify_documents(documents)
        
        # 生成嵌入向量
        texts = [doc['content'] for doc in classified_docs]
        embeddings = self.embedder.encode(texts)
        
        # 添加到向量数据库
        self.vector_db.add_documents(classified_docs, embeddings)
        
        # 记录更新
        self._log_update('add', len(documents))
    
    def update_documents(self, new_documents: List[Dict]):
        """更新知识库文档"""
        # 1. 分类新文档
        classified_new_docs = self._classify_documents(new_documents)
        
        # 2. 识别需要更新的旧文档（基于相似度或版本）
        docs_to_remove = self._identify_obsolete_documents(classified_new_docs)
        
        # 3. 移除过时文档
        if docs_to_remove:
            self.vector_db.delete_documents(docs_to_remove)
        
        # 4. 添加新文档
        self.add_documents(classified_new_docs)
        
        self._log_update('update', len(new_documents))
    
    def _classify_documents(self, documents: List[Dict]) -> List[Dict]:
        """对文档进行分类"""
        if not self.classifier.is_trained:
            return documents
        
        texts = [doc['content'] for doc in documents]
        categories = self.classifier.predict(texts)
        
        for i, doc in enumerate(documents):
            doc['metadata']['category'] = categories[i]
        
        return documents
    
    def _identify_obsolete_documents(self, new_documents: List[Dict]) -> List[str]:
        """识别过时的文档"""
        # 基于内容相似度或版本号识别需要更新的文档
        # 简化实现：返回空列表
        return []
    
    def _log_update(self, action: str, count: int):
        """记录更新日志"""
        self.update_log.append({
            'timestamp': datetime.now().isoformat(),
            'action': action,
            'document_count': count
        })
    
    def get_update_statistics(self) -> Dict:
        """获取更新统计"""
        if not self.update_log:
            return {}
        
        return {
            'total_updates': len(self.update_log),
            'last_update': self.update_log[-1]['timestamp'],
            'total_documents_added': sum(
                log['document_count'] for log in self.update_log 
                if log['action'] == 'add'
            )
        }