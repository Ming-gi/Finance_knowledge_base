# agents/smart_router.py
import logging
import os
import json
import time
from typing import Dict, Any, Tuple, List, Optional
import requests
from datetime import datetime, timedelta

class SmartRouter:
    """
    基于LLM的智能查询路由器
    用于分析查询意图并路由到合适的执行器
    """
    def __init__(self, deepseek_api_key: str = None):
        self.logger = logging.getLogger(__name__)
        self.deepseek_api_key = deepseek_api_key or os.environ.get('DEEPSEEK_API_KEY')
        self.api_base_url = "https://api.deepseek.com/v1/chat/completions"
        
        # 初始化性能统计
        self.stats = {
            'total_queries': 0,
            'llm_analyzed': 0,
            'template_matched': 0,
            'direct_routed': 0,
            'average_processing_time': 0,
            'processing_times': []
        }
        
        # 初始化各种提示模板
        self._init_prompts()
        
    def _init_prompts(self):
        """初始化提示模板"""
        # 查询意图分析提示
        self.intent_analysis_prompt = """
        你是一个专业的财务查询意图分析器。请分析用户的查询，并确定其意图类型和所需信息。
        
        查询: {query}
        
        请返回以下格式的JSON:
        {{
            "intent": "[sql查询|知识查询|总分不平分析|异常账号识别|交易追溯]",
            "confidence": [0-1之间的数字],
            "reason": "[简短说明原因]",
            "entities": ["[检测到的关键实体，如机构号、科目号等]"]
        }}
        
        注意：
        - sql查询：需要查询数据库获取具体数据的查询
        - 知识查询：需要从文档中获取解释、政策、流程等信息的查询
        - 总分不平分析：涉及账务总分不平的分析查询
        - 异常账号识别：识别异常账号的查询
        - 交易追溯：追溯特定交易的查询
        """
        
        # SQL生成提示模板
        self.sql_generation_prompt = """
        你是一个专业的SQL生成器，请根据用户查询和数据库模式生成精确的SQL查询。
        
        数据库模式信息：
        {schema_info}
        
        用户查询: {query}
        
        请返回格式良好的SQL查询，只包含SQL语句本身，不要包含其他解释。
        """
        
        # 总分不平问题分析提示
        self.balance_imbalance_analysis_prompt = """
        你是一个专业的财务分析师，请分析以下总分不平数据，找出可能的原因和模式。
        
        总分不平数据: {imbalance_data}
        
        请提供:
        1. 对不平情况的总体分析
        2. 可能的原因分类
        3. 建议的排查方向
        """
    
    def route_query(self, query: str) -> Tuple[str, Dict[str, Any]]:
        """
        路由查询到合适的执行器
        
        Args:
            query: 用户查询
            
        Returns:
            (executor_type, metadata)
        """
        start_time = time.time()
        self.stats['total_queries'] += 1
        
        try:
            # 1. 快速判断 - 基于关键词的直接路由
            direct_result = self._direct_route_check(query)
            if direct_result:
                executor_type, metadata = direct_result
                self.stats['direct_routed'] += 1
                return self._complete_routing(executor_type, metadata, start_time)
            
            # 2. 模板匹配 - 检查是否匹配预定义模板
            template_result = self._try_template_match(query)
            if template_result:
                executor_type, metadata = template_result
                self.stats['template_matched'] += 1
                return self._complete_routing(executor_type, metadata, start_time)
            
            # 3. LLM分析 - 使用LLM分析查询意图
            llm_result = self._analyze_with_llm(query)
            self.stats['llm_analyzed'] += 1
            
            # 根据分析结果路由
            intent = llm_result.get('intent', '知识查询')
            confidence = llm_result.get('confidence', 0.5)
            entities = llm_result.get('entities', [])
            
            if intent in ['sql查询', '总分不平分析', '异常账号识别', '交易追溯']:
                # 生成SQL查询
                sql_query = self._generate_sql(query, intent)
                metadata = {
                    'query': sql_query,
                    'intent': intent,
                    'confidence': confidence,
                    'reason': llm_result.get('reason', '基于LLM分析'),
                    'detected_entities': entities,
                    'strategy': 'llm_analysis'
                }
                
                # 设置业务类型
                if intent != 'sql查询':
                    metadata['business_type'] = intent
                
                return self._complete_routing('mysql', metadata, start_time)
            else:
                # 知识查询路由到RAG
                metadata = {
                    'query': query,
                    'intent': intent,
                    'confidence': confidence,
                    'reason': llm_result.get('reason', '基于LLM分析'),
                    'detected_entities': entities,
                    'strategy': 'llm_analysis'
                }
                return self._complete_routing('rag', metadata, start_time)
                
        except Exception as e:
            self.logger.error(f"智能路由失败: {str(e)}")
            # 回退到基本路由
            return self._fallback_routing(query, start_time)
    
    def _direct_route_check(self, query: str) -> Optional[Tuple[str, Dict[str, Any]]]:
        """快速的直接路由检查"""
        query_lower = query.lower()
        
        # SQL相关关键词直接路由到MySQL
        if any(keyword in query_lower for keyword in ['select ', 'from ', 'where ', 'sql']):
            return 'mysql', {
                'query': query,
                'is_raw_sql': True,
                'confidence': 0.95,
                'reason': '包含SQL关键词',
                'strategy': 'direct_route'
            }
        
        # 明确的知识查询关键词路由到RAG
        if any(keyword in query_lower for keyword in ['说明', '解释', '含义', '政策', '流程', '如何']):
            return 'rag', {
                'query': query,
                'confidence': 0.9,
                'reason': '包含知识查询关键词',
                'strategy': 'direct_route'
            }
        
        return None
    
    def _try_template_match(self, query: str) -> Optional[Tuple[str, Dict[str, Any]]]:
        """尝试匹配预定义模板"""
        # 总分不平模板
        if any(keyword in query for keyword in ['总分不平', '总分差额', 'tot_mint_dif']):
            sql = """
            SELECT 
                org_num, sbj_num, ccy, dt, tot_mint_dif, sbact_acct_bal, gnl_ldgr_bal
            FROM d1.std_uais_aitrp06_dd
            WHERE tot_mint_dif != 0
            ORDER BY org_num, sbj_num, dt
            """
            return 'mysql', {
                'query': sql,
                'business_type': '总分不平分析',
                'confidence': 0.85,
                'reason': '匹配总分不平模板',
                'strategy': 'template_match',
                'detected_entities': ['总分不平']
            }
        
        # 表结构查询模板
        if '表结构' in query or '字段' in query:
            sql = "SHOW TABLES"
            return 'mysql', {
                'query': sql,
                'confidence': 0.8,
                'reason': '匹配表结构查询模板',
                'strategy': 'template_match'
            }
        
        return None
    
    def _analyze_with_llm(self, query: str) -> Dict[str, Any]:
        """使用LLM分析查询意图"""
        prompt = self.intent_analysis_prompt.format(query=query)
        
        try:
            # 调用DeepSeek API
            response = self._call_deepseek_api([
                {"role": "system", "content": "你是一个专业的财务查询意图分析器，只输出JSON格式"},
                {"role": "user", "content": prompt}
            ])
            
            # 解析JSON响应
            result = json.loads(response)
            return result
            
        except Exception as e:
            self.logger.error(f"LLM意图分析失败: {str(e)}")
            # 返回默认分析结果
            return {
                "intent": "知识查询",
                "confidence": 0.5,
                "reason": "LLM分析失败，使用默认意图",
                "entities": []
            }
    
    def _generate_sql(self, query: str, intent: str) -> str:
        """生成SQL查询"""
        # 简化的SQL生成，实际应用中应基于数据库模式生成更精确的SQL
        if intent == '总分不平分析':
            return """
            SELECT 
                org_num, sbj_num, ccy, dt, tot_mint_dif, sbact_acct_bal, gnl_ldgr_bal
            FROM d1.std_uais_aitrp06_dd
            WHERE tot_mint_dif != 0
            ORDER BY org_num, sbj_num, dt
            LIMIT 100
            """
        elif intent == '异常账号识别':
            return """
            SELECT 
                d1.org_num, d1.sbj_num, d1.acct_num, d1.ccy, d1.sbact_acct_bal,
                d1.gnl_ldgr_bal, d4.tot_mint_dif
            FROM d1.std_ibs_aitbb02_di d1
            LEFT JOIN d1.std_uais_aitrp06_dd d4 
                ON d1.org_num = d4.org_num AND d1.sbj_num = d4.sbj_num AND d1.ccy = d4.ccy
            WHERE d4.tot_mint_dif != 0
            LIMIT 50
            """
        elif intent == '交易追溯':
            return """
            SELECT 
                txn_dt, vchr_num, amt, acct_num, sbj_num, ccy_symb

            FROM (
                SELECT * FROM std_uais_bptvchh_di
                UNION ALL
                SELECT * FROM std_uais_bptvchh_di_1
            ) AS combined_data
            WHERE acct_num LIKE '%' OR vchr_num LIKE '%'
            ORDER BY txn_dt DESC
            LIMIT 50
            """
        else:
            # 通用SQL查询
            return "SHOW TABLES"
    
    def _call_deepseek_api(self, messages: List[Dict[str, str]], max_tokens: int = 1000) -> Optional[str]:
        """调用DeepSeek API"""
        if not self.deepseek_api_key:
            self.logger.warning("DeepSeek API Key未配置")
            return None
        
        try:
            response = requests.post(
                self.api_base_url,
                headers={
                    "Authorization": f"Bearer {self.deepseek_api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "deepseek-chat",
                    "messages": messages,
                    "temperature": 0.1,
                    "max_tokens": max_tokens
                }
            )
            
            if response.status_code == 200:
                result = response.json()
                return result['choices'][0]['message']['content'].strip()
            else:
                self.logger.error(f"DeepSeek API调用失败，状态码: {response.status_code}")
                return None
                
        except Exception as e:
            self.logger.error(f"DeepSeek API调用错误: {str(e)}")
            return None
    
    def _fallback_routing(self, query: str, start_time: float) -> Tuple[str, Dict[str, Any]]:
        """回退路由逻辑"""
        query_lower = query.lower()
        
        # 简单的关键词匹配作为回退
        db_keywords = ['数据', '记录', '统计', '查询', '列表', '表格', '表单']
        doc_keywords = ['说明', '规定', '政策', '流程', '指南', '解释', '含义']
        
        db_score = sum(1 for keyword in db_keywords if keyword in query_lower)
        doc_score = sum(1 for keyword in doc_keywords if keyword in query_lower)
        
        if db_score > doc_score:
            return self._complete_routing('mysql', {
                'query': "SHOW TABLES",
                'confidence': 0.5,
                'reason': '回退模式，匹配数据库关键词',
                'strategy': 'fallback'
            }, start_time)
        else:
            return self._complete_routing('rag', {
                'query': query,
                'confidence': 0.5,
                'reason': '回退模式，匹配文档关键词',
                'strategy': 'fallback'
            }, start_time)
    
    def _complete_routing(self, executor_type: str, metadata: Dict[str, Any], start_time: float) -> Tuple[str, Dict[str, Any]]:
        """完成路由处理，添加处理时间等信息"""
        processing_time = time.time() - start_time
        metadata['processing_time'] = processing_time
        
        # 更新性能统计
        self.stats['processing_times'].append(processing_time)
        if len(self.stats['processing_times']) > 100:
            self.stats['processing_times'].pop(0)
        
        self.stats['average_processing_time'] = sum(self.stats['processing_times']) / len(self.stats['processing_times'])
        
        return executor_type, metadata
    
    def get_stats(self) -> Dict[str, Any]:
        """获取性能统计信息"""
        return self.stats.copy()