# finance_knowledge_base/data_processing/chunk_splitter.py
"""
文本分块器
专门负责文本分割策略
"""

import re
from typing import List

class ChunkSplitter:
    """文本分块器类"""
    
    def __init__(self, chunk_size=500, overlap=50):
        self.chunk_size = chunk_size
        self.overlap = overlap
    
    def split_text(self, text: str) -> List[str]:
        """分割文本为块"""
        if not text:
            return []
        
        # 按句子分割（中文标点）
        sentences = re.split(r'[。！？!?]', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        chunks = []
        current_chunk = ""
        
        for sentence in sentences:
            # 如果当前块加上新句子不超过chunk_size，则添加
            if len(current_chunk) + len(sentence) <= self.chunk_size:
                current_chunk += sentence + "。"
            else:
                # 保存当前块并开始新块
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = sentence + "。"
        
        # 添加最后一个块
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        # 应用重叠策略
        if self.overlap > 0 and len(chunks) > 1:
            chunks = self._apply_overlap(chunks)
        
        return chunks
    
    def _apply_overlap(self, chunks: List[str]) -> List[str]:
        """应用重叠策略"""
        overlapped_chunks = []
        
        for i in range(len(chunks)):
            # 计算上下文窗口
            start = max(0, i - 1)
            end = min(len(chunks), i + 2)
            
            # 合并上下文
            context = "".join(chunks[start:end])
            overlapped_chunks.append(context)
        
        return overlapped_chunks
    
    def split_documents(self, documents: List[dict]) -> List[dict]:
        """分割文档列表"""
        all_chunks = []
        
        for doc in documents:
            text = doc.get('cleaned_content', '')
            chunks = self.split_text(text)
            
            for i, chunk in enumerate(chunks):
                chunk_data = {
                    'doc_id': doc.get('file_path', ''),
                    'chunk_id': f"{doc.get('file_path', '')}_chunk_{i}",
                    'content': chunk,
                    'metadata': {
                        'file_type': doc.get('file_type', ''),
                        'chunk_index': i,
                        'total_chunks': len(chunks),
                        'original_file': doc.get('file_path', '')
                    }
                }
                all_chunks.append(chunk_data)
        
        return all_chunks