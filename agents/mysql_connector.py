# agents/mysql_connector.py
import pymysql
import logging
from typing import List, Dict, Any
from contextlib import contextmanager

class MySQLConnector:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger(__name__)
    
    @contextmanager
    def get_connection(self):
        """获取数据库连接的上下文管理器"""
        connection = None
        try:
            connection = pymysql.connect(**self.config)
            yield connection
        except Exception as e:
            self.logger.error(f"数据库连接失败: {str(e)}")
            raise
        finally:
            if connection:
                connection.close()
    
    def execute_query(self, query: str, params: tuple = None) -> List[Dict[str, Any]]:
        """执行SQL查询并返回结果"""
        with self.get_connection() as conn:
            with conn.cursor(pymysql.cursors.DictCursor) as cursor:
                try:
                    cursor.execute(query, params)
                    result = cursor.fetchall()
                    self.logger.info(f"查询成功，返回 {len(result)} 条记录")
                    return result
                except Exception as e:
                    self.logger.error(f"查询执行失败: {str(e)}")
                    raise
    
    def get_table_info(self, table_name: str) -> Dict[str, Any]:
        """获取表结构信息"""
        query = "DESCRIBE %s" % table_name
        return self.execute_query(query)
    
    def get_all_tables(self) -> List[str]:
        """获取数据库中所有表名"""
        query = "SHOW TABLES"
        result = self.execute_query(query)
        # 提取表名，处理不同MySQL版本的返回格式
        table_key = list(result[0].keys())[0]
        return [row[table_key] for row in result]