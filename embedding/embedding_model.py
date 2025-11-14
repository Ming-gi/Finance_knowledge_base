import numpy as np
from sentence_transformers import SentenceTransformer
import torch
from typing import List  # 添加了这一行导入

class BGEEmbedder:
    def __init__(self, model_name='BAAI/bge-large-zh', device=None):
        self.device = device or ('cuda' if torch.cuda.is_available() else 'cpu')
        self.model = SentenceTransformer(model_name, device=self.device)
        
        # 设置模型参数
        self.model.max_seq_length = 512
    
    def encode(self, texts: List[str], batch_size=32) -> np.ndarray:
        """将文本列表编码为向量"""
        if isinstance(texts, str):
            texts = [texts]
        
        embeddings = self.model.encode(
            texts,
            batch_size=batch_size,
            show_progress_bar=True,
            normalize_embeddings=True  # 重要：对向量进行归一化
        )
        
        return embeddings
    
    def get_embedding_dim(self) -> int:
        """获取向量维度"""
        return self.model.get_sentence_embedding_dimension()