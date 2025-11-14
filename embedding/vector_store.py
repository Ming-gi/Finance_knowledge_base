import chromadb
from chromadb.config import Settings
import numpy as np
from typing import List, Dict, Any

class VectorDatabase:
    def __init__(self, persist_directory: str = "./vector_db"):
        self.client = chromadb.PersistentClient(
            path=persist_directory,
            settings=Settings(anonymized_telemetry=False)
        )
        
        # 创建或获取集合
        self.collection = self.client.get_or_create_collection(
            name="finance_knowledge",
            metadata={"description": "财务知识库向量存储"}
        )
    
    def add_documents(self, documents: List[Dict], embeddings: np.ndarray = None):
        """添加文档到向量数据库"""
        ids = [doc['chunk_id'] for doc in documents]
        contents = [doc['content'] for doc in documents]
        metadatas = [doc['metadata'] for doc in documents]
        
        if embeddings is not None:
            # 如果提供了预计算的嵌入向量
            self.collection.add(
                embeddings=embeddings.tolist(),
                documents=contents,
                metadatas=metadatas,
                ids=ids
            )
        else:
            # 让ChromDB自动生成嵌入
            self.collection.add(
                documents=contents,
                metadatas=metadatas,
                ids=ids
            )
    
    def search(self, query_embedding: np.ndarray, top_k: int = 5) -> List[Dict]:
        """搜索相似文档"""
        results = self.collection.query(
            query_embeddings=query_embedding.tolist(),
            n_results=top_k,
            include=['documents', 'metadatas', 'distances']
        )
        
        formatted_results = []
        for i in range(len(results['documents'][0])):
            formatted_results.append({
                'content': results['documents'][0][i],
                'metadata': results['metadatas'][0][i],
                'score': 1 - results['distances'][0][i]  # 转换为相似度分数
            })
        
        return formatted_results
    
    def delete_documents(self, doc_ids: List[str]):
        """删除文档"""
        self.collection.delete(ids=doc_ids)
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """获取集合统计信息"""
        return self.collection.count()
    
    def clear_database(self):
        """清空向量数据库
        
        删除集合中的所有文档，重置向量数据库
        """
        # 删除当前集合
        self.client.delete_collection(name="finance_knowledge")
        
        # 重新创建空集合
        self.collection = self.client.get_or_create_collection(
            name="finance_knowledge",
            metadata={"description": "财务知识库向量存储"}
        )
     
    def get_all_documents(self, limit: int = None) -> List[Dict]:
        """获取向量数据库中的所有文档
        
        Args:
            limit: 返回文档的最大数量，None表示返回所有文档
            
        Returns:
            文档列表，每个文档包含id、内容和元数据
        """
        # 获取集合中的所有文档
        result = self.collection.get(include=['documents', 'metadatas'])
        
        documents = []
        for i in range(len(result['ids'])):
            doc = {
                'id': result['ids'][i],
                'content': result['documents'][i],
                'metadata': result['metadatas'][i]
            }
            documents.append(doc)
        
        # 如果设置了limit，则只返回指定数量的文档
        if limit is not None:
            documents = documents[:limit]
        
        return documents