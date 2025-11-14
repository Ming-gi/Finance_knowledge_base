# finance_knowledge_base/retrieval/cache_manager.py
"""
缓存管理器
负责查询结果的缓存管理
"""

import time
import hashlib
import pickle
from typing import Any, Dict
from pathlib import Path

class CacheManager:
    """缓存管理器类"""
    
    def __init__(self, cache_dir: str = "./cache", ttl: int = 3600):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.ttl = ttl  # 缓存存活时间（秒）
    
    def _get_cache_key(self, query: str) -> str:
        """生成缓存键"""
        return hashlib.md5(query.encode()).hexdigest()
    
    def _get_cache_path(self, cache_key: str) -> Path:
        """获取缓存文件路径"""
        return self.cache_dir / f"{cache_key}.pkl"
    
    def get(self, query: str) -> Any:
        """获取缓存结果"""
        cache_key = self._get_cache_key(query)
        cache_path = self._get_cache_path(cache_key)
        
        if cache_path.exists():
            # 检查是否过期
            if time.time() - cache_path.stat().st_mtime < self.ttl:
                with open(cache_path, 'rb') as f:
                    return pickle.load(f)
            else:
                # 删除过期缓存
                cache_path.unlink()
        
        return None
    
    def set(self, query: str, result: Any):
        """设置缓存结果"""
        cache_key = self._get_cache_key(query)
        cache_path = self._get_cache_path(cache_key)
        
        with open(cache_path, 'wb') as f:
            pickle.dump(result, f)
    
    def clear(self):
        """清空缓存"""
        for cache_file in self.cache_dir.glob("*.pkl"):
            cache_file.unlink()
    
    def clear_expired(self):
        """清理过期缓存"""
        current_time = time.time()
        for cache_file in self.cache_dir.glob("*.pkl"):
            if current_time - cache_file.stat().st_mtime >= self.ttl:
                cache_file.unlink()
    
    def get_stats(self) -> Dict[str, Any]:
        """获取缓存统计信息"""
        cache_files = list(self.cache_dir.glob("*.pkl"))
        current_time = time.time()
        
        valid_files = [
            f for f in cache_files 
            if current_time - f.stat().st_mtime < self.ttl
        ]
        
        return {
            'total_files': len(cache_files),
            'valid_files': len(valid_files),
            'cache_dir': str(self.cache_dir),
            'ttl': self.ttl
        }