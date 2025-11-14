from typing import List, Dict
import os
import requests
from embedding.embedding_model import BGEEmbedder
from embedding.vector_store import VectorDatabase

class RAGEngine:
    def __init__(self, vector_db: VectorDatabase, embedder: BGEEmbedder):
        self.vector_db = vector_db
        self.embedder = embedder
        # 从环境变量获取DeepSeek API Key，用户需要设置此环境变量
        self.deepseek_api_key = os.environ.get('DEEPSEEK_API_KEY')
        # DeepSeek API 端点
        self.deepseek_api_base = "https://api.deepseek.com/v1/chat/completions"
        
    def query(self, question: str, top_k: int = 5) -> Dict:
        """执行RAG查询"""
        # 1. 检索相关文档
        relevant_docs = self._retrieve(question, top_k)
        
        # 2. 构建上下文
        context = self._build_context(relevant_docs)
        
        # 3. 生成回答
        answer = self._generate_answer(question, context)
        
        return {
            'question': question,
            'answer': answer,
            # 'source_documents': relevant_docs,
            # 'context': context
        }
    
    def _retrieve(self, question: str, top_k: int) -> List[Dict]:
        """检索相关文档"""
        # 将问题转换为向量
        question_embedding = self.embedder.encode(question)
        
        # 在向量数据库中搜索
        results = self.vector_db.search(question_embedding, top_k)
        
        return results
    
    def _build_context(self, documents: List[Dict]) -> str:
        """构建上下文"""
        context_parts = []
        
        for i, doc in enumerate(documents):
            context_parts.append(f"[文档 {i+1}]: {doc['content']}")
        
        return "\n\n".join(context_parts)
    
    def _generate_answer(self, question: str, context: str) -> str:
        """使用DeepSeek API生成回答"""
        # 创建prompt
        prompt = f"""
        基于以下财务知识库内容，准确回答用户问题。请直接回答问题，不要添加额外的解释或问候语。
        
        问题：{question}
        
        相关上下文：
        {context}
        
        请基于上下文信息，提供专业、准确、简洁的回答：
        """
        
        # 如果有DeepSeek API Key，调用API生成回答
        if self.deepseek_api_key:
            try:
                # 调用DeepSeek API
                response = requests.post(
                    self.deepseek_api_base,
                    headers={
                        "Authorization": f"Bearer {self.deepseek_api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": "deepseek-chat",  # 使用DeepSeek的聊天模型
                        "messages": [
                            {"role": "system", "content": "你是一个专业的财务知识问答助手。请基于提供的上下文信息，准确回答用户问题。"},
                            {"role": "user", "content": prompt}
                        ],
                        "temperature": 0.3,  # 较低的温度以确保回答的准确性
                        "max_tokens": 1024
                    }
                )
                
                # 检查响应状态
                if response.status_code == 200:
                    result = response.json()
                    return result['choices'][0]['message']['content'].strip()
                else:
                    print(f"DeepSeek API调用失败，状态码: {response.status_code}")
                    print(f"错误信息: {response.text}")
            except Exception as e:
                print(f"调用DeepSeek API时发生错误: {str(e)}")
        
        # 当没有API Key或调用失败时，使用备用方法从文档中提取信息
        print("未使用DeepSeek API，使用备用方法生成回答")
        # 从最相关的文档中提取信息
        relevant_docs = self._retrieve(question, 3)
        if relevant_docs:
            # 提取文档中的关键段落
            key_points = []
            for doc in relevant_docs:
                # 按照句号分割段落
                paragraphs = doc['content'].split('。')
                # 找出包含问题关键词的段落
                for para in paragraphs:
                    if len(para.strip()) > 20:
                        key_points.append(para.strip() + '。')
                    if len(key_points) >= 3:
                        break
                if len(key_points) >= 3:
                    break
            
            if key_points:
                return "根据财务知识库内容：\n" + "\n".join(key_points[:3])
        
        # 如果都失败，返回默认回答
        return f"根据财务知识库，关于'{question}'的相关信息已检索到，但无法生成具体回答。请检查API配置或尝试更具体的问题。"