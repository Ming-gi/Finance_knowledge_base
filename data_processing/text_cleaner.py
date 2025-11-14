import re
import jieba
from typing import List, Dict
import hashlib

class DataCleaner:
    def __init__(self):
        # 财务领域特定词汇
        self.finance_terms = ['会计科目', '内部户', '总账', '挂销账', '营改增', '损益类']
        self._setup_jieba()
    
    def _setup_jieba(self):
        """设置结巴分词，添加财务专业词汇"""
        for term in self.finance_terms:
            jieba.add_word(term)
    
    def clean_documents(self, documents: List[Dict]) -> List[Dict]:
        """清洗文档列表"""
        cleaned_docs = []
        seen_content = set()  # 用于去重
        
        for doc in documents:
            cleaned_content = self._clean_text(doc['content'])
            
            # 生成内容哈希用于去重
            content_hash = hashlib.md5(cleaned_content.encode()).hexdigest()
            
            if content_hash not in seen_content and len(cleaned_content.strip()) > 50:
                seen_content.add(content_hash)
                cleaned_docs.append({
                    **doc,
                    'cleaned_content': cleaned_content,
                    'content_hash': content_hash
                })
        
        return cleaned_docs
    
    def _clean_text(self, text: str) -> str:
        """清洗单个文本"""
        if not text:
            return ""
        
        # 移除特殊字符但保留中文标点
        text = re.sub(r'[^\u4e00-\u9fa5，。！？；：""''（）《》\s\w]', '', text)
        
        # 标准化空白字符
        text = re.sub(r'\s+', ' ', text)
        
        # 移除页眉页脚等模式化文本
        text = self._remove_boilerplate(text)
        
        return text.strip()
    
    def _remove_boilerplate(self, text: str) -> str:
        """移除模板化文本（如页眉页脚）"""
        patterns = [
            r'第[一二三四五六七八九十\d]+页\s*共[一二三四五六七八九十\d]+页',
            r'文档编号：\s*\S+',
            r'版本：\s*v?\d+\.?\d*',
        ]
        
        for pattern in patterns:
            text = re.sub(pattern, '', text)
        
        return text
    
    def split_documents(self, documents: List[Dict], chunk_size=500, overlap=50) -> List[Dict]:
        """将文档分割成块"""
        chunks = []
        
        for doc in documents:
            text = doc['cleaned_content']
            text_chunks = self._split_text(text, chunk_size, overlap)
            
            for i, chunk in enumerate(text_chunks):
                chunks.append({
                    'doc_id': doc['file_path'],
                    'chunk_id': f"{doc['file_path']}_chunk_{i}",
                    'content': chunk,
                    'metadata': {
                        'file_type': doc['file_type'],
                        'chunk_index': i,
                        'total_chunks': len(text_chunks)
                    }
                })
        
        return chunks
    
    def _split_text(self, text: str, chunk_size: int, overlap: int) -> List[str]:
        """按语义分割文本"""
        sentences = re.split(r'[。！？]', text)
        chunks = []
        current_chunk = ""
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
                
            if len(current_chunk) + len(sentence) <= chunk_size:
                current_chunk += sentence + "。"
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = sentence + "。"
        
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        # 处理重叠
        if overlap > 0 and len(chunks) > 1:
            overlapped_chunks = []
            for i in range(len(chunks)):
                start = max(0, i - 1)
                end = min(len(chunks), i + 2)
                context = "".join(chunks[start:end])
                overlapped_chunks.append(context)
            return overlapped_chunks
        
        return chunks