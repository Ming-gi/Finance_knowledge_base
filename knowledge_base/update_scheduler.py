# finance_knowledge_base/knowledge_base/update_scheduler.py
"""
更新调度器
负责知识库的定时更新和维护
"""

import schedule
import time
import threading
import logging
from datetime import datetime
from pathlib import Path
from typing import Callable

class UpdateScheduler:
    """更新调度器类"""
    
    def __init__(self, knowledge_manager):
        self.knowledge_manager = knowledge_manager
        self.logger = logging.getLogger(__name__)
        self.scheduler_thread = None
        self.running = False
        
        # 默认调度配置
        self.schedule_config = {
            'daily_update': '06:00',  # 每天早上6点
            'weekly_cleanup': 'sunday 02:00',  # 每周日凌晨2点
            'monthly_optimization': '1 03:00'  # 每月1号凌晨3点
        }
    
    def start(self):
        """启动调度器"""
        if self.running:
            self.logger.warning("调度器已经在运行")
            return
        
        self.running = True
        self.scheduler_thread = threading.Thread(target=self._run_scheduler)
        self.scheduler_thread.daemon = True
        self.scheduler_thread.start()
        
        self.logger.info("知识库更新调度器已启动")
    
    def stop(self):
        """停止调度器"""
        self.running = False
        if self.scheduler_thread:
            self.scheduler_thread.join(timeout=10)
        self.logger.info("知识库更新调度器已停止")
    
    def _run_scheduler(self):
        """运行调度循环"""
        self._setup_schedules()
        
        while self.running:
            schedule.run_pending()
            time.sleep(60)  # 每分钟检查一次
    
    def _setup_schedules(self):
        """设置调度任务"""
        # 每日更新
        schedule.every().day.at(self.schedule_config['daily_update']).do(
            self._daily_update
        )
        
        # 每周清理
        schedule.every().sunday.at(self.schedule_config['weekly_cleanup']).do(
            self._weekly_cleanup
        )
        
        # 每月优化
        schedule.every().monday.at(self.schedule_config['monthly_optimization']).do(
            self._monthly_optimization
        )
    
    def _daily_update(self):
        """每日更新任务"""
        self.logger.info("执行每日知识库更新...")
        try:
            # 检查新文档并更新
            # 这里可以添加自动检测新文档的逻辑
            self.logger.info("每日更新完成")
        except Exception as e:
            self.logger.error(f"每日更新失败: {str(e)}")
    
    def _weekly_cleanup(self):
        """每周清理任务"""
        self.logger.info("执行每周知识库清理...")
        try:
            # 清理临时文件、过期缓存等
            self.logger.info("每周清理完成")
        except Exception as e:
            self.logger.error(f"每周清理失败: {str(e)}")
    
    def _monthly_optimization(self):
        """每月优化任务"""
        self.logger.info("执行每月知识库优化...")
        try:
            # 优化向量数据库索引等
            self.logger.info("每月优化完成")
        except Exception as e:
            self.logger.error(f"每月优化失败: {str(e)}")
    
    def add_custom_schedule(self, interval: str, task: Callable):
        """添加自定义调度任务"""
        if interval == 'daily':
            schedule.every().day.at('02:00').do(task)
        elif interval == 'weekly':
            schedule.every().monday.do(task)
        elif interval == 'monthly':
            schedule.every(30).days.do(task)
        else:
            self.logger.warning(f"不支持的间隔: {interval}")
    
    def get_scheduled_jobs(self):
        """获取所有调度任务"""
        return schedule.get_jobs()