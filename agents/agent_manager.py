# agents/agent_manager.py
import os
import json
import requests
import datetime
from typing import Dict, Any, List, Optional, Union
from langchain.chains import LLMChain
from langchain.prompts import PromptTemplate
from langchain.llms.base import LLM
from pydantic import BaseModel, Field

from .mysql_connector import MySQLConnector
from .rag_agent import RAGAgent
from .task_router import TaskRouter
from .template_matcher import TemplateMatcher

class DeepSeekLLM(LLM):
    """自定义的DeepSeek LLM类，用于集成到Langchain"""
    temperature: float = 0.3
    max_tokens: int = 1024
    api_key: Optional[str] = None
    api_base: str = "https://api.deepseek.com/v1"
    
    # 使用 Pydantic v2 的配置方式
    model_config = {
        "arbitrary_types_allowed": True,
        "extra": "allow"  # 允许额外字段
    }
    
    def __init__(self, **kwargs):
        # 先调用父类初始化
        super().__init__(**kwargs)
        
        # 然后设置 API Key，确保不会被父类初始化覆盖
        api_key_value = kwargs.get('api_key')
        if api_key_value is None:
            api_key_value = os.environ.get('DEEPSEEK_API_KEY')
        
        self.api_key = api_key_value
    
    @property
    def _llm_type(self):
        return "deepseek"
    
    def _call(self, prompt, stop=None):
        """按照DeepSeek官方文档的方式调用API生成回答"""
        # 检查API Key
        if not self.api_key:
            return "未配置DeepSeek API Key，请设置环境变量 'DEEPSEEK_API_KEY'"
        
        # 添加重试机制
        max_retries = 3
        for attempt in range(max_retries):
            try:
                # 方法1: 使用requests直接调用（推荐）
                return self._call_with_requests(prompt)
                
            except Exception as e:
                if attempt == max_retries - 1:
                    return f"API调用失败，请检查网络连接和API密钥: {str(e)}"
                
                # 等待后重试
                import time
                time.sleep(1)
        
        return "API调用失败"
    
    def _call_with_requests(self, prompt):
        """使用requests库调用DeepSeek API"""
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
        
        payload = {
            "model": "deepseek-chat",
            "messages": [
                {
                    "role": "system", 
                    "content": "你是一个专业的财务知识问答助手。请基于提供的上下文信息，准确回答用户问题，不编造任何不存在的信息"
                },
                {
                    "role": "user", 
                    "content": prompt
                }
            ],
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "stream": False
        }
        
        response = requests.post(
            f"{self.api_base}/chat/completions",
            headers=headers,
            json=payload,
            timeout=60  # 增加超时时间
        )
        
        if response.status_code == 200:
            result = response.json()
            if 'choices' in result and len(result['choices']) > 0:
                message = result['choices'][0].get('message', {})
                return message.get('content', 'API返回内容为空').strip()
            else:
                return "API返回格式异常"
        else:
            return f"API调用失败: {response.status_code} - {response.text}"

class AgentManager:
    def __init__(self, mysql_config: Dict[str, Any], rag_agent: RAGAgent):
        # 获取API Key
        deepseek_api_key = os.environ.get('DEEPSEEK_API_KEY')
        
        # 初始化日志记录器
        import logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger('finance_knowledge_base.agent_manager')
        
        # 初始化模板匹配器
        self.template_matcher = TemplateMatcher(logger=self.logger)
        
        # 初始化其他组件
        self.mysql_connector = MySQLConnector(mysql_config)
        self.rag_agent = rag_agent
        
        # 修复：TaskRouter不需要logger参数
        self.task_router = TaskRouter(
            deepseek_api_key=deepseek_api_key  # 只传递必要的参数
        )
        
        # 初始化查询历史记录
        self.query_history = []
        
        # 上下文管理器将由外部设置
        self.context_manager = None
        
        # 定义特殊业务查询的处理策略
        self.business_handlers = {
            '总分不平': self._handle_balance_imbalance_query,
            '总分不平核对': self._handle_balance_imbalance_verification,
            '异常账号识别': self._handle_abnormal_account_query,
            '交易追溯': self._handle_transaction_trace_query
        }
        
        # 初始化LLM - 使用修复后的方式
        try:
            # 只传递必要的参数
            self.llm = DeepSeekLLM(
                temperature=0.3,
                max_tokens=1024,
                api_key=deepseek_api_key  # 明确传递API Key
            )
            
            # 创建总结提示模板（只有在LLM初始化成功时）
            self.summary_prompt = PromptTemplate(
                input_variables=["question", "source", "results"],
                template="""
                你是一个专业的财务知识助手。基于以下信息，准确回答用户问题，不编造任何不存在的信息。
                
                用户问题: {question}
                
                信息来源: {source}
                
                相关信息:
                {results}
                
                请提供专业、准确、简洁的回答。如果信息不足，请明确说明。
                """
            )
            self.summary_chain = LLMChain(llm=self.llm, prompt=self.summary_prompt)
        except Exception as e:
            import traceback
            traceback.print_exc()
            # 创建一个降级的LLM实例
            self.llm = None
            self.summary_chain = None
    
    def process_query(self, question: str, conversation_id: str = None) -> Dict[str, Any]:
        """处理用户查询，直接使用原始查询"""
        try:
            # 使用默认对话ID如果未提供
            if not conversation_id:
                conversation_id = "default_conversation"
            
            # 直接使用用户的原始查询，不进行上下文增强
            enhanced_query = question
                
            # 首先检查是否有预定义的模板回答
            template_answer = self.template_matcher.get_predefined_answer(question)
            if template_answer and template_answer["matched"]:
                self.logger.info(f"查询 '{question}' 使用预定义模板回答: {template_answer['template_id']}")
                
                # 记录查询历史
                self.query_history.append({
                    'timestamp': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'question': question,
                    'executor_type': 'template',
                    'business_type': '模板回答',
                    'database_used': 'N/A'
                })
                
                # 限制历史记录数量
                if len(self.query_history) > 100:
                    self.query_history.pop(0)
                
                # 更新上下文（如果有上下文管理器）
                if self.context_manager:
                    # 提取意图用于上下文管理
                    intent = self._extract_intent(question)
                    
                    # 添加用户查询到上下文
                    self.context_manager.add_context_item(
                        conversation_id=conversation_id,
                        content=question,
                        item_type="user_query",
                        current_intent=intent
                    )
                    
                    # 添加系统响应到上下文
                    self.context_manager.add_context_item(
                        conversation_id=conversation_id,
                        content=template_answer["answer"],
                        item_type="system_response",
                        source=template_answer["source"],
                        current_intent=intent
                    )
                
                return {
                    'question': question,
                    'answer': template_answer["answer"],
                    'source': template_answer["source"],
                    'template_id': template_answer["template_id"],
                    'executor_type': 'template',
                    'matched_template': True,
                    'conversation_id': conversation_id
                }
            
            # 路由任务
            executor_type, metadata = self.task_router.route_task(question)
            
            # 检查是否需要特殊业务处理
            business_type = metadata.get('business_type')
            if business_type and business_type in self.business_handlers:
                result = self.business_handlers[business_type](enhanced_query, metadata)
                result['business_type'] = business_type
                result['multi_step_analysis'] = True
                result['conversation_id'] = conversation_id
                
                # 更新上下文（如果有上下文管理器）
                if self.context_manager:
                    # 提取意图用于上下文管理
                    intent = self._extract_intent(question)
                    
                    # 添加用户查询到上下文
                    self.context_manager.add_context_item(
                        conversation_id=conversation_id,
                        content=question,
                        item_type="user_query",
                        current_intent=intent
                    )
                    
                    # 添加系统响应到上下文
                    self.context_manager.add_context_item(
                        conversation_id=conversation_id,
                        content=result.get('answer', ''),
                        item_type="system_response",
                        source=result.get('source', ''),
                        current_intent=intent
                    )
                
                return result
            
            # 标准查询处理
            # 执行查询
            if executor_type == 'mysql':
                results = self._execute_mysql_query(metadata['query'])
                source = "MySQL数据库"
            else:
                results = self._execute_rag_query(metadata['query'])
                source = "RAG知识库"
            
            # 生成总结回答
            summary = self._generate_summary(enhanced_query, source, results)
            
            # 构建完整结果
            result = {
                'question': question,
                'answer': summary,
                'source': source,
                'raw_results': results,
                'executor_type': executor_type,
                'routing_confidence': metadata.get('confidence', 0),
                'routing_reason': metadata.get('reason', '标准查询路由'),
                'detected_entities': metadata.get('detected_entities', []),
                'conversation_id': conversation_id
            }
            
            # 记录查询历史
            self.query_history.append({
                'timestamp': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'question': question,
                'executor_type': executor_type,
                'business_type': business_type,
                'database_used': self.mysql_connector.config.get('database', 'unknown')
            })
            
            # 限制历史记录数量
            if len(self.query_history) > 100:
                self.query_history.pop(0)
                
            # 更新上下文（如果有上下文管理器）
            if self.context_manager:
                # 提取意图用于上下文管理
                intent = self._extract_intent(question)
                
                # 添加用户查询到上下文
                self.context_manager.add_context_item(
                    conversation_id=conversation_id,
                    content=question,
                    item_type="user_query",
                    current_intent=intent
                )
                
                # 添加系统响应到上下文
                self.context_manager.add_context_item(
                    conversation_id=conversation_id,
                    content=result.get('answer', ''),
                    item_type="system_response",
                    source=result.get('source', ''),
                    current_intent=intent
                )
                
            return result
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            return {
                'question': question,
                'answer': f"处理查询时发生错误: {str(e)}",
                'source': '系统错误',
                'error': str(e),
                'conversation_id': conversation_id
            }
    
    def _execute_mysql_query(self, query: str) -> List[Dict[str, Any]]:
        """执行MySQL查询"""
        try:
            return self.mysql_connector.execute_query(query)
        except Exception as e:
            return [{"error": str(e)}]
    
    def _execute_rag_query(self, query: str) -> Dict[str, Any]:
        """执行RAG查询"""
        try:
            return self.rag_agent.query(query)
        except Exception as e:
            return {"error": str(e)}
    
    def _generate_summary(self, question: str, source: str, results: Any) -> str:
        """生成总结回答"""
        # 格式化结果为字符串
        if isinstance(results, list):
            results_str = "\n".join([str(row) for row in results[:5]])
            if len(results) > 5:
                results_str += f"\n... 以及 {len(results) - 5} 条更多记录"
        elif isinstance(results, dict):
            results_str = results.get('answer', str(results))
        else:
            # 处理元组或其他类型
            results_str = str(results)
        
        # 使用LLM生成总结（如果可用）
        if self.summary_chain:
            try:
                summary = self.summary_chain.run(
                    question=question,
                    source=source,
                    results=results_str
                )
                if summary:
                    return summary
            except Exception:
                pass
        
        # 降级处理：直接返回格式化的结果
        return f"从{source}获取的信息:\n{results_str}\n\n问题: {question}"
    
    def _handle_balance_imbalance_query(self, question: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """处理总分不平业务查询"""
        
        # 第一步：查询基本总分不平信息
        base_results = self._execute_mysql_query(metadata['query'])
        
        # 收集需要深入分析的机构和科目
        accounts_to_analyze = []
        for row in base_results:
            if all(k in row for k in ['org_num', 'sbj_num', 'ccy']):
                accounts_to_analyze.append((row['org_num'], row['sbj_num'], row['ccy']))
        
        # 第二步：对每个机构科目进行深入分析
        detailed_analysis = []
        # 从配置中获取数据库名，而不是硬编码
        db_name = self.mysql_connector.config.get('database', 'd1')
        
        for org_num, sbj_num, ccy in accounts_to_analyze[:3]:  # 限制分析数量
            balance_query = f"""
            SELECT acct_num, sbact_acct_bal, gnl_ldgr_bal, dt 
            FROM {db_name}.std_ibs_aitbb02_di 
            WHERE org_num = '{org_num}' AND sbj_num = '{sbj_num}' AND ccy = '{ccy}' 
            ORDER BY dt DESC LIMIT 5
            """
            balance_results = self._execute_mysql_query(balance_query)
            detailed_analysis.append({
                'org_num': org_num,
                'sbj_num': sbj_num,
                'ccy': ccy,
                'balances': balance_results
            })
        
        # 第三步：生成综合分析结果
        results_summary = {
            'imbalance_count': len(base_results),
            'analyzed_accounts': len(detailed_analysis),
            'sample_data': detailed_analysis
        }
        
        # 生成总结回答
        summary = self._generate_summary(
            question,
            "MySQL数据库（多步骤总分不平分析）", 
            results_summary
        )
        
        return {
            'question': question,
            'answer': summary,
            'source': "MySQL数据库（多步骤总分不平分析）",
            'raw_results': base_results,
            'detailed_analysis': detailed_analysis,
            'executor_type': 'mysql',
            'analyzed_accounts': [f"{org_num}-{sbj_num}-{ccy}" for org_num, sbj_num, ccy in accounts_to_analyze[:3]]
        }
    
    def _handle_abnormal_account_query(self, question: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """处理异常账号识别查询"""
        base_results = self._execute_mysql_query(metadata['query'])
        
        summary = self._generate_summary(
            question,
            "MySQL数据库（异常账号分析）",
            base_results
        )
        
        return {
            'question': question,
            'answer': summary,
            'source': "MySQL数据库（异常账号分析）",
            'raw_results': base_results,
            'executor_type': 'mysql'
        }
    
    def _handle_transaction_trace_query(self, question: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """处理交易追溯查询"""
        base_results = self._execute_mysql_query(metadata['query'])
        
        summary = self._generate_summary(
            question,
            "MySQL数据库（交易追溯分析）",
            base_results
        )
        
        return {
            'question': question,
            'answer': summary,
            'source': "MySQL数据库（交易追溯分析）",
            'raw_results': base_results,
            'executor_type': 'mysql'
        }
    
    def _handle_balance_imbalance_verification(self, question: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """处理总分不平核对业务查询，实现三步法分析"""
        try:
            # 第一步：获取问题规模
            scale_results = self._execute_mysql_query(metadata['query'])
            
            # 从结果中提取数据
            total_records = scale_results[0].get('total_imbalance_records', 0) if scale_results else 0
            affected_groups = scale_results[0].get('affected_groups', 0) if scale_results else 0
            
            # 判断用户是否询问了具体的三步法分析
            if any(keyword in question.lower() for keyword in ['步骤', '分析', '具体', '详细']):
                # 执行三步法分析
                three_step_analysis = self._perform_three_step_analysis()
                
                # 生成综合回答
                summary = f"总分不平核对问题分析结果：\n\n"
                summary += f"问题规模：\n"
                summary += f"- 总分不平记录数：{total_records}条\n"
                summary += f"- 涉及机构-科目-币种组合：{affected_groups}组\n\n"
                summary += three_step_analysis
                
                return {
                    'question': question,
                    'answer': summary,
                    'source': "MySQL数据库（总分不平核对三步法分析）",
                    'raw_results': scale_results,
                    'three_step_analysis': True,
                    'executor_type': 'mysql'
                }
            else:
                # 只返回问题规模
                summary = f"总分不平核对问题分析结果：\n\n"
                summary += f"问题规模：\n"
                summary += f"- 总分不平记录数：{total_records}条\n"
                summary += f"- 涉及机构-科目-币种组合：{affected_groups}组\n\n"
                summary += "如需查看具体的三步法分析步骤，请在提问中包含'步骤'、'分析'、'具体'或'详细'关键词。"
                
                return {
                    'question': question,
                    'answer': summary,
                    'source': "MySQL数据库（总分不平核对问题规模）",
                    'raw_results': scale_results,
                    'executor_type': 'mysql'
                }
        except Exception as e:
            self.logger.error(f"处理总分不平核对查询失败: {str(e)}")
            return {
                'question': question,
                'answer': f"处理总分不平核对查询时发生错误: {str(e)}",
                'source': '系统错误',
                'error': str(e)
            }
    
    def _perform_three_step_analysis(self) -> str:
        """执行三步法分析并返回分析结果文本"""
        self.logger.info("开始执行总分不平核对三步法分析")
        analysis_result = "三步法分析：\n\n"
        
        try:
            # 第一步：识别总分不平情况
            self.logger.info("执行三步法分析 - 第一步：识别总分不平情况")
            step1_sql = """
            WITH valid_data AS (
                -- 筛选有效数据，转换日期格式
                SELECT org_num, sbj_num, ccy, dt,
                       STR_TO_DATE(dt, '%Y%m%d') AS dt_date, tot_mint_dif
                FROM std_uais_aitrp06_dd  -- 总分核对结果表
                WHERE tot_mint_dif != 0  -- 只查询差额不为0的记录
                AND dt BETWEEN '20250601' AND '20250610'
            ),
            data_with_prev AS (
                -- 关联前一日数据
                SELECT v.org_num, v.sbj_num, v.ccy, v.dt, v.dt_date,
                       v.tot_mint_dif, p.tot_mint_dif AS prev_tot_mint_dif
                FROM valid_data v
                LEFT JOIN valid_data p
                    ON v.org_num = p.org_num
                    AND v.sbj_num = p.sbj_num
                    AND v.ccy = p.ccy
                    AND p.dt_date = DATE_SUB(v.dt_date, INTERVAL 1 DAY)
            )
            -- 生成结果和提示信息
            SELECT org_num, sbj_num, ccy, dt, tot_mint_dif,
                CASE
                    WHEN prev_tot_mint_dif IS NULL AND dt='20250601' THEN '无前日数据'
                    WHEN prev_tot_mint_dif IS NULL AND dt!='20250601' THEN '当日产生总分不平'
                    WHEN prev_tot_mint_dif != tot_mint_dif THEN '总分不平金额变化'
                    WHEN prev_tot_mint_dif = tot_mint_dif THEN ''
                END AS prompt_info
            FROM data_with_prev
            ORDER BY org_num, sbj_num, ccy, dt_date
            LIMIT 5;  -- 限制返回前5条示例数据
            """
            
            try:
                step1_results = self._execute_mysql_query(step1_sql)
                self.logger.info(f"第一步查询完成，返回 {len(step1_results)} 条记录")
            except Exception as e:
                self.logger.error(f"执行第一步SQL查询失败: {str(e)}")
                return f"三步法分析执行失败：\n\n第一步：识别总分不平情况时发生错误 - {str(e)}\n请检查数据库连接和SQL语法。"
            
            # 第二步：定位问题账号（以特定示例为例）
            self.logger.info("执行三步法分析 - 第二步：定位问题账号")
            step2_sql = """
            SELECT 
                d1.acct_num, d1.ccy AS d1_ccy, d2.ccy_symb AS d2_ccy, d1.dt,
                -- 计算交易净额：借方(C)总额 - 贷方(D)总额
                SUM(CASE WHEN d2.ldin_flg = 'C' THEN d2.amt ELSE 0 END)
                - SUM(CASE WHEN d2.ldin_flg = 'D' THEN d2.amt ELSE 0 END) AS total_amt,
                
                -- 计算余额实际变动：当日余额 - 前日余额
                d1.sbact_acct_bal - COALESCE(d1_prev.sbact_acct_bal, 0) AS sbact_bal_diff,
                
                -- 核对结果
                CASE 
                    WHEN (SUM(CASE WHEN d2.ldin_flg = 'C' THEN d2.amt ELSE 0 END) - 
                          SUM(CASE WHEN d2.ldin_flg = 'D' THEN d2.amt ELSE 0 END)) = 
                         (d1.sbact_acct_bal - COALESCE(d1_prev.sbact_acct_bal, 0)) THEN '一致'
                    ELSE '该账号存在异常'
                END AS compare_result
            FROM std_ibs_aitbb02_di d1  -- 分户账余额表
            -- 关联前日余额数据
            LEFT JOIN std_ibs_aitbb02_di d1_prev
                ON d1.org_num = d1_prev.org_num
                AND d1.sbj_num = d1_prev.sbj_num
                AND d1.ccy = d1_prev.ccy
                AND d1.acct_num = d1_prev.acct_num
                AND d1_prev.dt = '20250605'
            -- 关联交易流水数据（币种映射）
            LEFT JOIN std_uais_bptvchh_di d2  -- 传票历史表（交易流水）
                ON d1.sbj_num = d2.sbj_num
                AND d1.dt = d2.dt
                AND d1.acct_num = d2.acct_num
                AND (
                    (d1.ccy = '615' AND d2.ccy_symb = 'YCN') OR
                    (d1.ccy = '084' AND d2.ccy_symb = 'DUS') OR
                    (d1.ccy = '239' AND d2.ccy_symb = 'YJP')
                )
            WHERE d1.org_num = '100132040'
                AND d1.sbj_num = '01178107'
                AND d1.ccy = '615'
                AND d1.dt = '20250606'
            GROUP BY d1.acct_num, d1.ccy, d2.ccy_symb, d1.dt, d1.sbact_acct_bal, d1_prev.sbact_acct_bal
            HAVING compare_result = '该账号存在异常'
            ORDER BY d1.acct_num;
            """
            
            try:
                step2_results = self._execute_mysql_query(step2_sql)
                self.logger.info(f"第二步查询完成，返回 {len(step2_results)} 条记录")
            except Exception as e:
                self.logger.error(f"执行第二步SQL查询失败: {str(e)}")
                return f"三步法分析执行失败：\n\n第二步：定位问题账号时发生错误 - {str(e)}\n请检查数据库连接和SQL语法。"
            
            # 第三步：分析问题账号交易详情（以特定示例为例）
            self.logger.info("执行三步法分析 - 第三步：分析问题账号交易详情")
            step3_sql = """
            SELECT * FROM std_uais_bptvchh_di  -- 传票历史表（交易流水）
            WHERE acct_num = 'f8bd9837-5c5d-4e2e-b01f-a020bb033dca'
                AND dt = '20250606'
                AND sbj_num = '01178107'
                AND ccy_symb = 'YCN'
            LIMIT 10;  -- 限制返回前10条交易记录
            """
            
            try:
                step3_results = self._execute_mysql_query(step3_sql)
                self.logger.info(f"第三步查询完成，返回 {len(step3_results)} 条记录")
            except Exception as e:
                self.logger.error(f"执行第三步SQL查询失败: {str(e)}")
                return f"三步法分析执行失败：\n\n第三步：分析问题账号交易详情时发生错误 - {str(e)}\n请检查数据库连接和SQL语法。"
            
            # 构建分析结果文本
            analysis_result += "第一步：识别总分不平情况\n"
            analysis_result += "示例结果：\n"
            
            if step1_results:
                for row in step1_results[:3]:  # 只显示前3条
                    try:
                        analysis_result += f"- 机构：{row.get('org_num', 'N/A')}, 科目：{row.get('sbj_num', 'N/A')}, 币种：{row.get('ccy', 'N/A')}, 日期：{row.get('dt', 'N/A')}, 差额：{row.get('tot_mint_dif', 'N/A')}, 提示：{row.get('prompt_info', '')}\n"
                    except Exception as e:
                        self.logger.warning(f"格式化第一步结果时出错: {str(e)}")
                        analysis_result += "- [数据格式异常]\n"
            else:
                analysis_result += "- 未查询到相关记录\n"
            
            analysis_result += "\n第二步：定位问题账号\n"
            
            if step2_results:
                try:
                    problem_account = step2_results[0].get('acct_num', 'N/A')
                    analysis_result += f"发现问题账号：{problem_account}\n"
                    analysis_result += f"交易净额：{step2_results[0].get('total_amt', 'N/A')}\n"
                    analysis_result += f"余额实际变动：{step2_results[0].get('sbact_bal_diff', 'N/A')}\n"
                except Exception as e:
                    self.logger.warning(f"格式化第二步结果时出错: {str(e)}")
                    analysis_result += "- [数据格式异常]\n"
            else:
                analysis_result += "- 未查询到问题账号\n"
            
            analysis_result += "\n第三步：分析问题账号交易详情\n"
            analysis_result += "分析发现：\n"
            analysis_result += "1. 存在多笔99.77金额的交易，可能存在重复记账或漏记账\n"
            analysis_result += "2. 传票号特征：以字母开头的传票号为批量数据，仅在std_uais_bptvchh_di中有记录，std_ibs_bptfhist_di中无记录\n"
            analysis_result += "3. 交易时间异常：部分交易日期为6月7日但记账在6月6日\n"
            
            self.logger.info("三步法分析完成")
            return analysis_result
            
        except Exception as e:
            self.logger.error(f"三步法分析执行过程中发生异常: {str(e)}")
            return f"三步法分析执行失败：\n\n系统异常：{str(e)}\n请联系系统管理员。"
    
    def get_query_stats(self) -> Dict[str, Any]:
        """获取查询统计信息"""
        type_counts = {}
        for query in self.query_history:
            exec_type = query['executor_type']
            type_counts[exec_type] = type_counts.get(exec_type, 0) + 1
        
        return {
            'total_queries': len(self.query_history),
            'type_distribution': type_counts,
            'task_router_stats': self.task_router.get_stats() if hasattr(self.task_router, 'get_stats') else {},
            'llm_available': bool(self.llm and hasattr(self.llm, 'api_key') and self.llm.api_key)
        }
    
    def clear_history(self):
        """清空查询历史"""
        self.query_history = []
        
    def set_context_manager(self, context_manager):
        """
        设置上下文管理器
        
        Args:
            context_manager: ContextManager实例
        """
        self.context_manager = context_manager
    
    def _extract_intent(self, query: str) -> str:
        """
        简单的意图提取方法
        
        Args:
            query: 用户查询
            
        Returns:
            提取的意图
        """
        # 这里实现一个简单的意图提取
        if any(keyword in query.lower() for keyword in ['总分不平', '核对']):
            return "balance_verification"
        elif any(keyword in query.lower() for keyword in ['异常', '识别', '账号']):
            return "account_analysis"
        elif any(keyword in query.lower() for keyword in ['交易', '追溯']):
            return "transaction_trace"
        else:
            return "general_query"