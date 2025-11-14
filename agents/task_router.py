# agents/task_router.py
import re
import logging
import json
import time
from typing import Dict, Any, Tuple, List, Optional
import requests
from datetime import datetime, timedelta

class TaskRouter:
    def __init__(self, database_schema: Dict[str, Any] = None, deepseek_api_key: str = None, logger: logging.Logger = None):
        # 使用传入的logger或创建默认logger
        self.logger = logger or logging.getLogger(__name__)
        
        # 定义规则来判断查询类型
        self.sql_keywords = ['SELECT', 'FROM', 'WHERE', 'INSERT', 'UPDATE', 'DELETE', 'JOIN', 'CREATE', 'ALTER', 'DROP']
        self.database_keywords = ['数据', '记录', '统计', '查询', '列表', '表格', '表单', '数据库', '字段', '列']
        self.document_keywords = ['说明', '规定', '政策', '流程', '指南', '解释', '含义', '文档', '文件', '手册']
        
        # 数据库模式信息（表结构、字段等）
        self.database_schema = database_schema or self._load_bank_schema()
        
        # DeepSeek API 配置
        self.deepseek_api_key = deepseek_api_key
        self.api_base_url = "https://api.deepseek.com/v1"
        
        # 业务特定关键词
        self.business_keywords = {
            '总分不平': ['总分不平', '总分差额', 'tot_mint_dif'],
            '总分不平核对': ['总分不平核对', '总分核对', '总账分户对账', '总账核对'],
            '分户余额': ['分户余额', 'sbact_acct_bal'],
            '总账余额': ['总账余额', 'gnl_ldgr_bal'],
            '交易查询': ['交易', '流水', '传票', 'txn', 'vchr'],
            '机构科目': ['机构号', '科目号', 'org_num', 'sbj_num']
        }
        
        # 预定义模板缓存
        self.template_cache = {}
        self._init_templates()
        
        # 性能统计
        self.stats = {
            'template_queries': 0,
            'llm_queries': 0,
            'fallback_queries': 0
        }
    
    def _load_bank_schema(self) -> Dict[str, Any]:
        """加载银行数据库模式信息"""
        return {
            "tables": {
                "d1.std_ibs_aitbb02_di": {
                    "description": "分户余额表",
                    "columns": ["acg_dt", "acct_num", "org_num", "sbj_num", "ccy", "sbact_acct_bal", "gnl_ldgr_bal", "dt"],
                    "alias": "d1"
                },
                "std_uais_bptvchh_di": {
                    "description": "传票历史表", 
                    "columns": ["ldin_flg", "rd_flg", "txn_dt", "orig_txn_dt", "amt", "acg_dt", "txn_tm", "orig_vchr_num", "vchr_num", "vchr_inr_serl", "acg_org_num", "acct_num", "sbj_num", "ccy_symb", "dt"],
                    "alias": "d2"
                },
                "d1.std_ibs_bptfhist_di": {
                    "description": "金融交易历史表",
                    "columns": ["acg_dt", "orig_txn_log_num_rvrs", "log_num_serl_num", "acct_num", "vchr_num", "aplct_stm_seq_num", "dbt_cr_id", "acg_acct_num", "txn_ccy", "txn_amt", "crn_bal", "txn_ofst_dt", "orig_txn_acg_dt", "orig_txn_log_num", "dt"],
                    "alias": "d3"
                },
                "d1.std_uais_aitrp06_dd": {
                    "description": "总分核对结果表",
                    "columns": ["org_num", "sbj_num", "ccy", "sbact_acct_bal", "gnl_ldgr_bal", "tot_mint_dif", "dt"],
                    "alias": "d4"
                }
            },
            "relationships": [
                "d4.org_num = d1.org_num AND d4.sbj_num = d1.sbj_num AND d4.ccy = d1.ccy",
                "d1.acct_num = d2.acct_num AND d1.sbj_num = d2.sbj_num",
                "d2.vchr_num = d3.vchr_num"
            ],
            "business_rules": {
                "总分不平分析": "查询总分差额不为0的记录，并与前日数据对比分类",
                "异常账号识别": "通过分户余额变动与交易流水对比识别异常账号",
                "交易追溯": "根据异常账号追溯相关交易信息"
            }
        }
    
    def _init_templates(self):
        """初始化预定义SQL模板"""
        # 总分不平基础查询模板
        self.template_cache['basic_imbalance'] = """
        SELECT 
            org_num,
            sbj_num, 
            ccy,
            dt,
            tot_mint_dif,
            sbact_acct_bal,
            gnl_ldgr_bal
        FROM d1.std_uais_aitrp06_dd
        WHERE tot_mint_dif != 0
        ORDER BY org_num, sbj_num, ccy, dt
        """
        
        # 表结构查询模板
        self.template_cache['table_structure'] = "SHOW TABLES"
    
    def route_task(self, query: str) -> Tuple[str, Dict[str, Any]]:
        """
        路由任务到合适的执行器 - 混合策略版本
        返回: (executor_type, metadata)
        """
        start_time = time.time()
        query_upper = query.upper()
        
        # 1. 检查是否包含SQL关键字
        if any(keyword in query_upper for keyword in self.sql_keywords):
            self.logger.info(f"检测到SQL查询: {query}")
            return 'mysql', {'query': query, 'is_raw_sql': True}
        
        # 2. 混合策略：先尝试模板匹配，再使用LLM
        result = self._hybrid_query_processing(query)
        
        processing_time = time.time() - start_time
        self.logger.info(f"查询处理完成，耗时: {processing_time:.2f}s，策略: {result['strategy']}")
        
        if result['intent'] == 'database':
            return 'mysql', {
                'query': result['sql'], 
                'original_query': query, 
                'is_raw_sql': False,
                'strategy': result['strategy'],
                'processing_time': processing_time,
                'business_type': result.get('business_type'),
                'generated_by_llm': result['strategy'] == 'llm'
            }
        else:
            return 'rag', {'query': query}
    
    def _hybrid_query_processing(self, query: str) -> Dict[str, Any]:
        """
        混合策略查询处理
        策略优先级：模板 > LLM > 规则回退
        """
        # 1. 尝试模板匹配（最快）
        template_result = self._try_template_match(query)
        if template_result['matched']:
            self.stats['template_queries'] += 1
            return template_result
        
        # 2. 如果有API密钥，尝试LLM处理
        if self.deepseek_api_key:
            llm_result = self._try_llm_processing(query)
            if llm_result['success']:
                self.stats['llm_queries'] += 1
                return llm_result
        
        # 3. 回退到规则处理
        self.stats['fallback_queries'] += 1
        return self._fallback_processing(query)
    
    def _try_template_match(self, query: str) -> Dict[str, Any]:
        """ 
        尝试使用预定义模板匹配查询
        """
        query_lower = query.lower()
        
        # 简单查询模板匹配
        if any(word in query_lower for word in ['所有表', '表列表', '显示表']):
            return {
                'matched': True,
                'strategy': 'template',
                'intent': 'database',
                'sql': self.template_cache['table_structure'],
                'business_type': '表结构查询'
            }
        
        # 总分不平基础查询
        if any(keyword in query_lower for keyword in self.business_keywords['总分不平']) and \
           ('查询' in query_lower or '显示' in query_lower or '列出' in query_lower):
            return {
                'matched': True,
                'strategy': 'template', 
                'intent': 'database',
                'sql': self.template_cache['basic_imbalance'],
                'business_type': '总分不平基础查询'
            }
        
        # 标准业务查询检测
        business_type = self._detect_business_query(query)
        if business_type:
            sql = self._generate_business_sql_template(query, business_type)
            if sql:
                return {
                    'matched': True,
                    'strategy': 'template',
                    'intent': 'database',
                    'sql': sql,
                    'business_type': business_type
                }
        
        return {'matched': False}
    
    def _try_llm_processing(self, query: str) -> Dict[str, Any]:
        """
        使用LLM处理查询
        """
        schema_info = self._format_schema_for_prompt()
        
        prompt = f"""
        请分析以下银行数据查询的意图，并根据数据库结构生成相应的SQL语句。
        
        数据库结构信息:
        {schema_info}
        
        用户查询: "{query}"
        
        请按以下步骤思考：
        1. 判断是否为业务查询（总分不平分析、异常账号识别、交易追溯等）
        2. 如果是业务查询，识别具体的业务类型
        3. 提取关键参数（机构号、科目号、币种、日期、账号等）
        4. 生成准确、安全的SQL语句
        
        业务规则说明：
        - 总分不平分析：查询tot_mint_dif不为0的记录，并与前日数据对比分类
        - 异常账号识别：对比分户余额变动与交易流水净额，识别不一致的账号
        - 交易追溯：根据账号、日期查询相关交易明细
        
        请以JSON格式返回结果：
        {{
            "is_business_query": true/false,
            "business_type": "总分不平分类分析/异常账号识别/交易追溯分析/无",
            "intent": "database/document",
            "extracted_params": {{
                "org_num": "机构号",
                "sbj_num": "科目号", 
                "ccy": "币种",
                "dt": "日期",
                "acct_num": "账号"
            }},
            "sql": "生成的SQL语句",
            "explanation": "简要解释生成的SQL逻辑"
        }}
        """
        
        try:
            response = self._call_deepseek_api([
                {"role": "system", "content": "你是银行数据分析专家，擅长将自然语言转换为准确的SQL查询。"},
                {"role": "user", "content": prompt}
            ], max_tokens=1500)
            
            if response:
                try:
                    # 先打印响应内容用于调试
                    self.logger.debug(f"DeepSeek API 响应: {response[:500]}..." if len(response) > 500 else response)
                    # 移除Markdown代码块标记
                    cleaned_response = response.strip()
                    if cleaned_response.startswith('```json'):
                        cleaned_response = cleaned_response[7:]  # 移除 '```json' 前缀
                    if cleaned_response.endswith('```'):
                        cleaned_response = cleaned_response[:-3]  # 移除 '```' 后缀
                    cleaned_response = cleaned_response.strip()
                    # 尝试解析JSON
                    result = json.loads(cleaned_response)
                    
                    # 验证SQL安全性（基础检查）
                    sql = self._validate_sql(result.get('sql', ''))
                    
                    return {
                        'success': True,
                        'strategy': 'llm',
                        'intent': result.get('intent', 'database'),
                        'sql': sql,
                        'business_type': result.get('business_type'),
                        'explanation': result.get('explanation', ''),
                        'extracted_params': result.get('extracted_params', {})
                    }
                except json.JSONDecodeError as e:
                    self.logger.error(f"LLM查询处理失败: {e}，响应内容: {response[:200]}..." if len(response) > 200 else response)
                    # 增强的错误处理：如果响应看起来包含有效的JSON内容，尝试直接提取
                    try:
                        # 尝试提取JSON部分
                        json_match = re.search(r'\{.*\}', cleaned_response, re.DOTALL)
                        if json_match:
                            result = json.loads(json_match.group())
                            sql = self._validate_sql(result.get('sql', ''))
                            return {
                                'success': True,
                                'strategy': 'llm',
                                'intent': result.get('intent', 'database'),
                                'sql': sql,
                                'business_type': result.get('business_type'),
                                'explanation': result.get('explanation', ''),
                                'extracted_params': result.get('extracted_params', {})
                            }
                    except Exception as nested_e:
                        self.logger.error(f"尝试提取JSON部分失败: {str(nested_e)}")
                except Exception as e:
                    self.logger.error(f"处理LLM响应时发生错误: {str(e)}")
            
        except Exception as e:
            self.logger.error(f"LLM查询处理失败: {e}")
        
        return {'success': False}
    
    def _fallback_processing(self, query: str) -> Dict[str, Any]:
        """
        回退处理策略 - 增强版本，确保数据库查询能被正确识别
        """
        # 1. 尝试业务查询检测
        business_type = self._detect_business_query(query)
        if business_type:
            sql = self._generate_business_sql_template(query, business_type)
            return {
                'success': True,
                'strategy': 'fallback_template',
                'intent': 'database',
                'sql': sql,
                'business_type': business_type
            }
        
        # 2. 增强的数据库查询检测 - 优先检测总分不平核对查询
        query_lower = query.lower()
        # 检查是否包含总分不平核对相关关键词
        if any(keyword in query_lower for keyword in self.business_keywords['总分不平核对']):
            # 生成总分不平核对SQL
            sql = self._generate_balance_imbalance_sql(query)
            return {
                'success': True,
                'strategy': 'enhanced_fallback',
                'intent': 'database',
                'sql': sql,
                'business_type': '总分不平核对'
            }
        
        # 3. 检测总分不平相关查询
        if any(keyword in query_lower for keyword in self.business_keywords['总分不平']) and \
           any(action_word in query_lower for action_word in ['分析', '查询', '结合', '数据库', '数据']):
            # 生成总分不平分析SQL
            date_match = re.search(r'(\d{4}年?\d{1,2}月?\d{1,2}日?|\d{8})', query)
            target_date = date_match.group(1) if date_match else "20250601"
            
            # 标准化日期格式
            if '年' in target_date:
                target_date = target_date.replace('年', '').replace('月', '').replace('日', '')
                
            # 生成详细的总分不平分析SQL
            sql = self._generate_balance_imbalance_sql(query)
            return {
                'success': True,
                'strategy': 'enhanced_fallback',
                'intent': 'database',
                'sql': sql,
                'business_type': '总分不平分析'
            }
        
        # 3. 基于规则的基础查询
        intent = self._classify_intent_rules(query)
        if intent == 'database':
            sql = self._simple_nl_to_sql(query)
            return {
                'success': True,
                'strategy': 'fallback_rules',
                'intent': 'database',
                'sql': sql
            }
        
        # 4. 默认返回文档查询
        return {
            'success': True,
            'strategy': 'fallback',
            'intent': 'document',
            'sql': ''
        }
    
    def _validate_sql(self, sql: str) -> str:
        """
        基础SQL安全性验证
        """
        # 移除危险操作
        dangerous_keywords = ['DROP', 'DELETE', 'UPDATE', 'INSERT', 'ALTER', 'CREATE', 'TRUNCATE']
        sql_upper = sql.upper()
        
        for keyword in dangerous_keywords:
            if keyword in sql_upper and 'WHERE' not in sql_upper:
                self.logger.warning(f"检测到潜在危险SQL操作: {sql}")
                return "SELECT '危险操作已被阻止' as warning"
        
        return sql
    
    def _detect_business_query(self, query: str) -> Optional[str]:
        """检测是否为特定的业务查询"""
        query_lower = query.lower()
        
        # 检测总分不平核对查询（优先级最高）
        if any(keyword in query_lower for keyword in self.business_keywords['总分不平核对']):
            return "总分不平核对"
        
        # 检测总分不平相关查询
        if any(keyword in query_lower for keyword in self.business_keywords['总分不平']):
            if '分类' in query_lower or '对比' in query_lower or '三类' in query_lower:
                return "总分不平分类分析"
            elif '查询' in query_lower or '筛选' in query_lower:
                return "总分不平基础查询"
        
        # 检测异常账号识别
        if ('异常' in query_lower or '问题账号' in query_lower or '不一致' in query_lower) and \
           any(keyword in query_lower for keyword in self.business_keywords['分户余额'] + self.business_keywords['交易查询']):
            return "异常账号识别"
        
        # 检测交易追溯
        if ('交易' in query_lower or '传票' in query_lower) and '异常' in query_lower:
            return "交易追溯分析"
        
        return None
    
    def _generate_business_sql_template(self, query: str, business_type: str) -> str:
        """使用模板生成业务SQL（快速路径）"""
        if business_type == "总分不平核对":
            # 特殊处理：总分不平核对查询，返回问题规模统计SQL - 确保返回正确的字段名
            return """
            SELECT 
                COUNT(*) AS total_imbalance_records,
                COUNT(DISTINCT CONCAT(org_num, '-', sbj_num, '-', ccy)) AS affected_groups
            FROM std_uais_aitrp06_dd
            WHERE tot_mint_dif != 0
            AND dt BETWEEN '20250601' AND '20250610'
            """
        elif business_type == "总分不平分类分析":
            return self._generate_balance_imbalance_sql(query)
        elif business_type == "总分不平基础查询":
            return self.template_cache['basic_imbalance']
        elif business_type == "异常账号识别":
            return self._generate_abnormal_account_sql(query)
        elif business_type == "交易追溯分析":
            return self._generate_transaction_trace_sql(query)
        else:
            return self._simple_nl_to_sql(query)
    
    def _generate_balance_imbalance_sql(self, query: str) -> str:
        """
        生成完整的总分不平分析SQL
        支持多种分析场景：基础不平查询、分类分析、趋势分析
        """
        # 提取日期信息
        date_match = re.search(r'(\d{4}年?\d{1,2}月?\d{1,2}日?|\d{8})', query)
        target_date = date_match.group(1) if date_match else "20250601"
        
        # 标准化日期格式
        if '年' in target_date:
            target_date = target_date.replace('年', '').replace('月', '').replace('日', '')
        
        # 确保日期格式适合SQL查询
        if len(target_date) >= 8:
            date_part = target_date[:8]
        else:
            date_part = "20250601"  # 默认日期
        
        # 判断是否需要进行分类分析
        query_lower = query.lower()
        needs_classification = any(keyword in query_lower for keyword in ['分类', '对比', '趋势', '变化'])
        
        if needs_classification:
            # 分类分析SQL - 完整版本
            sql = f"""
            WITH current_data AS (
                SELECT 
                    org_num,
                    sbj_num,
                    ccy,
                    dt,
                    tot_mint_dif,
                    sbact_acct_bal,
                    gnl_ldgr_bal,
                    CAST(CONCAT(SUBSTR(dt, 1, 4), '-', SUBSTR(dt, 5, 2), '-', SUBSTR(dt, 7, 2)) AS DATE) as dt_date
                FROM std_uais_aitrp06_dd
                WHERE dt = '{date_part}'
                AND tot_mint_dif != 0
            ),
            previous_data AS (
                SELECT 
                    c1.org_num,
                    c1.sbj_num,
                    c1.ccy,
                    c1.dt as current_dt,
                    c1.tot_mint_dif as current_tot_mint_dif,
                    c1.sbact_acct_bal as current_sbact_bal,
                    c1.gnl_ldgr_bal as current_gnl_bal,
                    c2.dt as previous_dt,
                    c2.tot_mint_dif as previous_tot_mint_dif,
                    c2.sbact_acct_bal as previous_sbact_bal,
                    c2.gnl_ldgr_bal as previous_gnl_bal
                FROM current_data c1
                LEFT JOIN std_uais_aitrp06_dd c2 ON 
                    c1.org_num = c2.org_num 
                    AND c1.sbj_num = c2.sbj_num 
                    AND c1.ccy = c2.ccy
                    AND c2.dt = DATE_FORMAT(DATE_SUB(STR_TO_DATE('{date_part}', '%Y%m%d'), INTERVAL 1 DAY), '%Y%m%d')
            ),
            change_analysis AS (
                SELECT 
                    org_num,
                    sbj_num,
                    ccy,
                    current_dt,
                    current_tot_mint_dif,
                    previous_tot_mint_dif,
                    current_sbact_bal,
                    previous_sbact_bal,
                    current_gnl_bal,
                    previous_gnl_bal,
                    CASE
                        WHEN previous_tot_mint_dif IS NULL THEN '新出现的不平'
                        WHEN previous_tot_mint_dif = 0 THEN '当日新增不平'
                        WHEN previous_tot_mint_dif != current_tot_mint_dif THEN '差额变化'
                        ELSE '持续不平'
                    END as imbalance_type,
                    CASE
                        WHEN previous_tot_mint_dif IS NULL THEN 1
                        WHEN previous_tot_mint_dif = 0 THEN 2
                        WHEN previous_tot_mint_dif != current_tot_mint_dif THEN 3
                        ELSE 4
                    END as imbalance_code
                FROM previous_data
            )
            SELECT 
                org_num,
                sbj_num,
                ccy,
                current_dt as dt,
                current_tot_mint_dif as tot_mint_dif,
                previous_tot_mint_dif,
                current_sbact_bal,
                current_gnl_bal,
                imbalance_type,
                ABS(current_tot_mint_dif) as abs_difference,
                ABS(current_tot_mint_dif - COALESCE(previous_tot_mint_dif, 0)) as abs_change
            FROM change_analysis
            ORDER BY imbalance_code, abs_difference DESC
            """
        else:
            # 基础不平查询SQL
            sql = f"""
            SELECT 
                org_num,
                sbj_num,
                ccy,
                dt,
                tot_mint_dif,
                sbact_acct_bal,
                gnl_ldgr_bal,
                ABS(tot_mint_dif) as abs_difference
            FROM d1.std_uais_aitrp06_dd
            WHERE dt = '{date_part}'
            AND tot_mint_dif != 0
            ORDER BY abs_difference DESC
            """
        
        return sql
    
    def _generate_abnormal_account_sql(self, query: str) -> str:
        """生成异常账号识别SQL"""
        patterns = {
            'org_num': r'机构号\s*[:：]?\s*(\d+)',
            'sbj_num': r'科目号\s*[:：]?\s*(\w+)', 
            'ccy': r'币种\s*[:：]?\s*(\w+)',
            'dt': r'日期\s*[:：]?\s*(\d{8})'
        }
        
        params = {}
        for key, pattern in patterns.items():
            match = re.search(pattern, query)
            if match:
                params[key] = match.group(1)
        
        org_num = params.get('org_num', '100132040')
        sbj_num = params.get('sbj_num', '01178107') 
        ccy = params.get('ccy', '615')
        dt = params.get('dt', '20250606')
        
        ccy_mapping = {
            '615': 'YCN',
            '084': 'DUS', 
            '239': 'YJP'
        }
        ccy_symb = ccy_mapping.get(ccy, 'YCN')
        
        sql = f"""
        WITH current_d1 AS (
            SELECT 
                acct_num,
                org_num,
                sbj_num,
                ccy,
                sbact_acct_bal as current_bal,
                dt
            FROM d1.std_ibs_aitbb02_di
            WHERE dt = '{dt}'
                AND org_num = {org_num}
                AND sbj_num = '{sbj_num}'
                AND ccy = '{ccy}'
        ),
        previous_d1 AS (
            SELECT 
                acct_num,
                org_num, 
                sbj_num,
                ccy,
                sbact_acct_bal as previous_bal,
                dt
            FROM d1.std_ibs_aitbb02_di
            WHERE dt = DATE_FORMAT(DATE_SUB(STR_TO_DATE('{dt}', '%Y%m%d'), INTERVAL 1 DAY), '%Y%m%d')
                AND org_num = {org_num}
                AND sbj_num = '{sbj_num}'
                AND ccy = '{ccy}'
        ),
        d2_transactions AS (
            SELECT 
                acct_num,
                sbj_num,
                SUM(CASE WHEN ldin_flg = 'C' THEN amt ELSE 0 END) as credit_amt,
                SUM(CASE WHEN ldin_flg = 'D' THEN amt ELSE 0 END) as debit_amt,
                SUM(CASE WHEN ldin_flg = 'C' THEN amt ELSE -amt END) as net_amt
            FROM (
                SELECT * FROM std_uais_bptvchh_di
                UNION ALL
                SELECT * FROM std_uais_bptvchh_di_1
            ) AS combined_data
            WHERE dt = '{dt}'
                AND sbj_num = '{sbj_num}'
                AND ccy_symb = '{ccy_symb}'
            GROUP BY acct_num, sbj_num
        )
        SELECT 
            c.acct_num,
            c.org_num,
            c.sbj_num, 
            c.ccy,
            c.current_bal,
            COALESCE(p.previous_bal, 0) as previous_bal,
            (c.current_bal - COALESCE(p.previous_bal, 0)) as sbact_bal_diff,
            COALESCE(t.net_amt, 0) as total_amt,
            CASE 
                WHEN (c.current_bal - COALESCE(p.previous_bal, 0)) = COALESCE(t.net_amt, 0) THEN '一致'
                ELSE '该账号存在异常'
            END as check_result
        FROM current_d1 c
        LEFT JOIN previous_d1 p ON c.acct_num = p.acct_num
        LEFT JOIN d2_transactions t ON c.acct_num = t.acct_num AND c.sbj_num = t.sbj_num
        ORDER BY c.acct_num
        """
        
        return sql
    
    def _generate_transaction_trace_sql(self, query: str) -> str:
        """生成交易追溯SQL"""
        acct_num_match = re.search(r'账号\s*[:：]?\s*([\w-]+)', query)
        acct_num = acct_num_match.group(1) if acct_num_match else 'f8bd9837-5c5d-4e2e-b01f-a020bb033dca'
        
        dt_match = re.search(r'日期\s*[:：]?\s*(\d{8})', query)
        dt = dt_match.group(1) if dt_match else '20250606'
        
        sql = f"""
        SELECT 
            vchr_num,
            ldin_flg,
            rd_flg,
            amt,
            acg_dt,
            txn_tm,
            acct_num,
            sbj_num,
            ccy_symb
        FROM (
            SELECT * FROM std_uais_bptvchh_di
            UNION ALL
            SELECT * FROM std_uais_bptvchh_di_1
        ) AS combined_data
        WHERE dt = '{dt}'
            AND acct_num = '{acct_num}'
        ORDER BY txn_tm, vchr_num
        """
        
        return sql
    
    def _call_deepseek_api(self, messages: List[Dict[str, str]], max_tokens: int = 1000) -> Optional[str]:
        """调用 DeepSeek API"""
        if not self.deepseek_api_key:
            return None
            
        # 添加重试机制
        max_retries = 3
        retry_count = 0
        
        while retry_count < max_retries:
            try:
                headers = {
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {self.deepseek_api_key}"
                }
                
                payload = {
                    "model": "deepseek-chat",
                    "messages": messages,
                    "max_tokens": max_tokens,
                    "temperature": 0.1,
                    "stream": False
                }
                
                # 添加SSL验证选项和超时设置
                response = requests.post(
                    f"{self.api_base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                    timeout=30,
                    verify=False  # 禁用SSL验证以解决证书问题
                )
                
                # 检查响应状态
                if response.status_code == 200:
                    try:
                        # 安全解析JSON
                        result = response.json()
                        # 检查必要的键是否存在
                        if "choices" in result and result["choices"] and \
                           "message" in result["choices"][0] and \
                           "content" in result["choices"][0]["message"]:
                            return result["choices"][0]["message"]["content"]
                        else:
                            self.logger.error(f"DeepSeek API 返回数据格式不正确: {result}")
                            return None
                    except json.JSONDecodeError as e:
                        self.logger.error(f"DeepSeek API 响应解析失败: {str(e)}")
                        return None
                else:
                    self.logger.error(f"DeepSeek API 调用失败: {response.status_code} - {response.text}")
                    # 重试前等待
                    time.sleep(2)
                    retry_count += 1
                    if retry_count >= max_retries:
                        return None
                        
            except requests.exceptions.SSLError as ssl_e:
                self.logger.error(f"DeepSeek API SSL错误: {str(ssl_e)}")
                # SSL错误时直接重试
                retry_count += 1
                if retry_count >= max_retries:
                    return None
            except requests.exceptions.Timeout as timeout_e:
                self.logger.error(f"DeepSeek API 超时错误: {str(timeout_e)}")
                retry_count += 1
                if retry_count >= max_retries:
                    return None
            except Exception as e:
                self.logger.error(f"DeepSeek API 调用异常: {str(e)}")
                return None
                
        # 所有重试都失败
        return None
    
    def _classify_intent_rules(self, query: str) -> str:
        """基于规则的意图分类"""
        tokens = set(query.lower().split())
        
        db_score = sum(1 for keyword in self.database_keywords if keyword in tokens)
        doc_score = sum(1 for keyword in self.document_keywords if keyword in tokens)
        
        return 'database' if db_score > doc_score else 'document'
    
    def _format_schema_for_prompt(self) -> str:
        """格式化数据库模式信息用于提示词"""
        schema_text = "数据库表结构:\n"
        for table_name, table_info in self.database_schema.get("tables", {}).items():
            alias = table_info.get('alias', '')
            schema_text += f"- {table_name} ({alias}): {table_info.get('description', '')}\n"
            schema_text += f"  字段: {', '.join(table_info.get('columns', []))}\n"
        
        if "relationships" in self.database_schema:
            schema_text += "\n表关系:\n"
            for rel in self.database_schema["relationships"]:
                schema_text += f"- {rel}\n"
        
        if "business_rules" in self.database_schema:
            schema_text += "\n业务规则:\n"
            for rule, desc in self.database_schema["business_rules"].items():
                schema_text += f"- {rule}: {desc}\n"
        
        return schema_text
    
    def _simple_nl_to_sql(self, natural_language: str) -> str:
        """简单的自然语言到 SQL 转换"""
        query = natural_language.lower()
        
        if '所有' in query and ('表' in query or '表格' in query):
            return "SHOW TABLES"
        elif '表结构' in query or '字段' in query:
            table_match = re.search(r'(?:表|表格)([^，。,\s]+)', query)
            if table_match:
                table_name = table_match.group(1)
                return f"DESCRIBE {table_name}"
            return "SHOW TABLES"
        elif any(keyword in query for keyword in ['不平', '差异', '余额']):
            return self._generate_balance_imbalance_sql(query)
        
        return "SHOW TABLES"
    
    def get_stats(self) -> Dict[str, Any]:
        """获取性能统计"""
        total_queries = sum(self.stats.values())
        if total_queries > 0:
            stats_with_percent = {
                'template_queries': f"{self.stats['template_queries']} ({self.stats['template_queries']/total_queries*100:.1f}%)",
                'llm_queries': f"{self.stats['llm_queries']} ({self.stats['llm_queries']/total_queries*100:.1f}%)",
                'fallback_queries': f"{self.stats['fallback_queries']} ({self.stats['fallback_queries']/total_queries*100:.1f}%)",
                'total_queries': total_queries
            }
            return stats_with_percent
        return self.stats.copy()


# 使用示例和测试
if __name__ == "__main__":
    import os
    
    # 设置日志
    logging.basicConfig(level=logging.INFO)
    
    # 初始化路由器
    router = TaskRouter(
        deepseek_api_key=os.getenv("DEEPSEEK_API_KEY")
    )
    
    # 测试查询 - 涵盖各种场景
    test_queries = [
        # 模板匹配查询（快速）
        "显示所有表",
        "查询所有总分不平记录",
        
        # 业务模板查询
        "查询总分不平分类分析，日期20250601",
        "查询机构号100132040科目号01178107币种615在20250606的异常账号",
        "查询账号f8bd9837-5c5d-4e2e-b01f-a020bb033dca在20250606的交易信息",
        
        # 复杂查询（可能需要LLM）
        "帮我分析2025年6月哪些机构的总分差额变化最大",
        "找出在6月份出现总分不平但之前没有问题的机构和科目",
        
        # 文档查询
        "请假政策是什么",
        "如何申请年假"
    ]
    
    print("开始测试混合策略查询处理...")
    print("=" * 60)
    
    for i, query in enumerate(test_queries, 1):
        print(f"\n{i}. 查询: '{query}'")
        
        executor_type, metadata = router.route_task(query)
        
        print(f"   执行器: {executor_type}")
        if executor_type == 'mysql':
            print(f"   策略: {metadata.get('strategy', 'unknown')}")
            print(f"   业务类型: {metadata.get('business_type', 'N/A')}")
            print(f"   处理时间: {metadata.get('processing_time', 0):.3f}s")
            sql_preview = metadata['query'][:100] + "..." if len(metadata['query']) > 100 else metadata['query']
            print(f"   SQL预览: {sql_preview}")
        
        print("-" * 40)
    
    # 显示统计信息
    print("\n" + "=" * 60)
    print("性能统计:")
    stats = router.get_stats()
    for key, value in stats.items():
        print(f"  {key}: {value}")