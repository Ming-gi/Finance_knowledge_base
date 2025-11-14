# finance_knowledge_base/config/__init__.py
"""
配置管理模块
负责系统配置和参数管理
"""

import os
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from .settings import Settings

__all__ = [
    'Settings',
]