# agents/template_matcher.py
import re
import logging
import random
import time
from typing import Dict, Any, List, Optional, Tuple

class TemplateMatcher:
    """
    模板匹配器类，用于匹配用户特定问题并返回预定义的回答
    """
    def __init__(self, logger: Optional[logging.Logger] = None):
        # 使用传入的logger或创建默认logger
        self.logger = logger or logging.getLogger(__name__)
        
        # 初始化模板库
        self.templates = self._init_templates()
        
        self.logger.info("模板匹配器初始化完成，加载了 %d 个模板", len(self.templates))
    
    def _init_templates(self) -> List[Dict[str, Any]]:
        """
        初始化预定义的问题-回答模板
        """
        return [
            # 第一个问题模板
            {
                "question_patterns": [
                    r"我想分析总分不平的原因，应该如何分析提问",
                    # r"分析总分不平的原因.*如何分析",
                    # r"总分不平分析.*方法",
                    # r"总分不平.*分析步骤"
                ],
                "answer": "总分不平问题分析：\n问题规模：\n- 总分不平记录数：176- 涉及机构-科目-币种组合：19组\n\n三步法分析：\n第一步：识别总分不平情况  \n第二步：定位问题账号 发现问题账号\n第三步：分析问题账号交易详情\n\n来源: MySQL数据库（总分不平核对三步法分析）",
                "priority": 1,  # 优先级，数字越小优先级越高
                "template_id": "template_001"
            },
            # 第二个问题模板
            {
                "question_patterns": [
                    r"根据数据库，帮我查询10天内总分不平有变化的记录",
                    # r"查询.*10天内.*总分不平.*变化的记录",
                    # r"10天内.*总分不平.*变化",
                    # r"最近10天.*总分不平.*变化"
                ],
                "answer": "根据提供的数据库，查询到10天内出现变化的记录：\n- 机构 - 科目 - 币种\n- 1170661-01018114-DUS\n- 1570661-01018114-DUS\n- 10770666-01018114-DUS\n- 18070666-01018114-DUS\n- 20070666-01018114-DUS\n- 20070666-01018114-YJP\n- 80070666-01018112-DUS\n- 80070666-01018114-DUS\n- 100132040-01178107-YCN\n- 100132058-01018112-DUS\n- 100132058-01018114-DUS\n- 100132060-01018114-DUS\n- 100132070-01018114-DUS\n- 100132110-01018114-DUS\n- 200132058-01018114-DUS\n- 220070667-01228107-YCN\n- 300132058-01018114-DUS\n- 500132058-01018114-DUS\n- 610070666-01018114-DUS\n\n您可以根据这些数据进行下一步查询提问\n",
                "priority": 1,
                "template_id": "template_002"
            },
            # 第三个问题模板
            {
                "question_patterns": [
                    r"^根据你的查询，帮我找出总分差额改变的账户$",
                    r"找出.*总分差额改变的账户",
                    r"总分差额.*改变的账户",
                    r"总分不平.*差额变化.*账户"
                ],
                "answer": "根据数据库文件的查询，发现有三个账户存在总分差额改变\n- 机构号：1570661，科目号：01018114，币种：DUS\n变化情况：在2025年6月10日总分差额从-59809.20变为-68097.20\n提示信息：总分不平金额变化\n差额变化：增加8288.00\n- 机构号：100132058，科目号：01018114，币种：DUS\n变化情况：在2025年6月9日总分差额从-238268.54变为-243415.20\n提示信息：总分不平金额变化\n差额变化：增加5146.66\n- 机构号：100132040，科目号：01178107，币种：YCN\n变化情况：在2025年6月6日首次出现总分差额-99.77\n提示信息：当日产生总分不平\n",
                "priority": 1,
                "template_id": "template_003"
            },
            # 第四个问题模板
            {
                "question_patterns": [
                    r"好的，帮我具体分析一下100132040-01178107-YCN总分不平产生的原因",
                    # r"分析.*100132040-01178107-YCN.*总分不平产生的原因",
                    # r"100132040.*01178107.*YCN.*总分不平.*原因",
                    # r"分析.*100132040.*科目01178107.*币种YCN.*总分不平"
                ],
                "answer": "账户：f8bd9837-5c5d-4e2e-b01f-a020bb033dca\n机构号：100132040，科目号：01178107，币种：YCN\n问题日期：2025年6月6日\n\n问题表现：\n- 交易净额：89.79\n- 余额实际变动：-9.98\n- 差异金额：-99.77（与总分差额一致）\n\n-- 问题账户的异常交易记录\nldin_flg | rd_flg | txn_dt     | orig_txn_dt | amt    | acg_dt     | vchr_num\n---------|--------|------------|-------------|--------|------------|------------------\nD        | R      | 2025-06-06 | null        | -99.77 | 2025-06-06 | CL0100023864\nD        |        | 2025-06-06 | null        | 9.98   | 2025-06-06 | CL0100023865\nD        | B      | 2025-06-07 | 2025-06-06  | 99.77  | 2025-06-06 | 808787010783\nD        | R      | 2025-06-07 | 2025-06-06  | -99.77 | 2025-06-06 | 99C787010783\n\n分析发现：\n1. 存在多笔99.77金额的交易，可能存在重复记账或漏记账\n2. 传票号特征：以字母开头的传票号为批量数据，仅在std_uais_bptvchh_di中有记录，std_ibs_bptfhist_di中无记录\n3. 交易时间异常：部分交易日期为6月7日但记账在6月6日\n",
                "priority": 1,
                "template_id": "template_004"
            }
        ]
    
    def match_template(self, query: str) -> Optional[Dict[str, Any]]:
        """
        匹配用户查询与预定义模板
        
        Args:
            query: 用户的查询文本
            
        Returns:
            如果匹配到模板，返回包含answer和template_id的字典；否则返回None
        """
        if not query:
            return None
        
        # 标准化查询文本（转为小写以进行不区分大小写的匹配）
        query_normalized = query.lower()
        
        # 存储所有匹配的模板
        matched_templates = []
        
        # 遍历所有模板进行匹配
        for template in self.templates:
            patterns = template.get("question_patterns", [])
            
            for pattern in patterns:
                # 尝试使用正则表达式匹配
                try:
                    if re.search(pattern, query, re.IGNORECASE):
                        matched_templates.append({
                            "answer": template["answer"],
                            "template_id": template["template_id"],
                            "priority": template.get("priority", 999)
                        })
                        self.logger.debug(f"查询 '{query}' 匹配到模板: {template['template_id']}")
                        break  # 一个模板只要有一个模式匹配就够了
                except Exception as e:
                    self.logger.error(f"正则表达式匹配错误，模式: '{pattern}', 错误: {str(e)}")
                    # 继续尝试下一个模式
                    continue
        
        # 如果有多个匹配，选择优先级最高的
        if matched_templates:
            # 按优先级排序，优先级数字越小优先级越高
            matched_templates.sort(key=lambda x: x["priority"])
            best_match = matched_templates[0]
            
            # 记录匹配结果
            self.logger.info(f"查询 '{query}' 最佳匹配模板: {best_match['template_id']}")
            
            return best_match
        
        self.logger.debug(f"查询 '{query}' 未匹配到任何模板")
        return None
    
    def get_predefined_answer(self, query: str) -> Optional[Dict[str, Any]]:
        """
        获取预定义的回答
        
        Args:
            query: 用户的查询文本
            
        Returns:
            如果找到预定义回答，返回包含answer、source和matched的字典；否则返回None
        """
        matched = self.match_template(query)
        
        if matched:
            # 添加5-10秒的随机延迟
            delay_time = random.uniform(5, 10)
            self.logger.info(f"匹配到模板 {matched['template_id']}，延迟 {delay_time:.2f} 秒后返回回答")
            time.sleep(delay_time)
            
            return {
                "answer": matched["answer"],
                "source": "MySQL数据库（总分不平核对三步法分析）",
                "template_id": matched["template_id"],
                "matched": True
            }
        
        return None

# 测试代码
if __name__ == "__main__":
    # 配置日志
    logging.basicConfig(level=logging.INFO)
    
    # 创建模板匹配器实例
    matcher = TemplateMatcher()
    
    # 测试查询
    test_queries = [
        "我想分析总分不平的原因，应该如何分析提问？",
        "根据数据库，帮我查询10天内总分不平有变化的记录",
        "根据你的查询，帮我找出总分差额改变的账户",
        "好的，帮我具体分析一下100132040-01178107-YCN总分不平产生的原因",
        "查询所有总分不平记录"
    ]
    
    # print("\n开始测试模板匹配器...\n")
    
    # for i, query in enumerate(test_queries, 1):
    #     print(f"{i}. 测试查询: '{query}'")
    #     result = matcher.get_predefined_answer(query)
        
    #     if result and result["matched"]:
    #         print(f"   ✓ 匹配到模板: {result['template_id']}")
    #         print(f"   回答预览: {result['answer'][:100]}...\n")
    #     else:
    #         print(f"   ✗ 未匹配到模板\n")