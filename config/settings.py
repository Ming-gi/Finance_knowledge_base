# finance_knowledge_base/config/settings.py
"""
系统配置设置
"""

import os
from pathlib import Path

class Settings:
    """系统配置类"""
    
    # 项目根目录
    PROJECT_ROOT = Path(__file__).parent.parent
    
    # 数据目录配置
    DATA_DIR = PROJECT_ROOT / "data"
    FINANCE_DOCS_DIR = DATA_DIR / "finance_docs"
    MODELS_DIR = PROJECT_ROOT / "models"
    VECTOR_DB_DIR = PROJECT_ROOT / "vector_db"
    LOGS_DIR = PROJECT_ROOT / "logs"
    
    # 创建必要的目录
    for directory in [DATA_DIR, FINANCE_DOCS_DIR, MODELS_DIR, VECTOR_DB_DIR, LOGS_DIR]:
        directory.mkdir(parents=True, exist_ok=True)
    
    # 嵌入模型配置
    EMBEDDING_MODEL = "BAAI/bge-large-zh"
    EMBEDDING_DEVICE = "cuda"  # 或 "cpu"
    EMBEDDING_BATCH_SIZE = 32
    EMBEDDING_MAX_SEQ_LENGTH = 512
    
    # 文本处理配置
    CHUNK_SIZE = 500
    CHUNK_OVERLAP = 50
    MIN_TEXT_LENGTH = 50
    
    # 检索配置
    TOP_K_RESULTS = 5
    SIMILARITY_THRESHOLD = 0.7
    
    # OCR配置
    OCR_LANGUAGES = ['ch']
    OCR_USE_ANGLE_CLS = True
    
    # 分类模型配置
    CLASSIFIER_MODEL_PATH = MODELS_DIR / "text_classifier.pkl"
    CLASSIFICATION_CATEGORIES = {
        'accounting_subject': '会计科目',
        'internal_account': '内部户管理', 
        'general_ledger': '总账管理',
        'suspense_account': '挂销账处理',
        'tax_business': '税务业务',
        'year_end': '年终决算',
        'other': '其他'
    }
    
    # 日志配置
    LOG_LEVEL = "INFO"
    LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # 支持的文档格式
    SUPPORTED_FORMATS = {
        '.pdf': 'PDF文档',
        '.docx': 'Word文档',
        '.xlsx': 'Excel文件',
        '.xls': 'Excel文件',
        '.txt': '文本文件',
        '.png': '图片文件',
        '.jpg': '图片文件',
        '.jpeg': '图片文件'
    }
    
    # MySQL数据库配置
    MYSQL_CONFIG = {
        'host': '125.216.245.40',
        'port': 3306,
        'user': 'gu',
        'password': '123',  # 密码将在运行时从安全存储获取
        'database': 'd1',
        'charset': 'utf8mb4'
    }
    
    @classmethod
    def get_vector_db_path(cls):
        """获取向量数据库路径"""
        return str(cls.VECTOR_DB_DIR)
    
    @classmethod
    def get_classifier_path(cls):
        """获取分类器模型路径"""
        return str(cls.CLASSIFIER_MODEL_PATH)
    
    @classmethod
    def get_log_config(cls):
        """获取日志配置"""
        return {
            'level': cls.LOG_LEVEL,
            'format': cls.LOG_FORMAT,
            'filename': str(cls.LOGS_DIR / 'finance_kb.log')
        }

# 创建全局配置实例
settings = Settings()