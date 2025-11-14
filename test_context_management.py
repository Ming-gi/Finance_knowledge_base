#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
上下文管理功能测试脚本
用于演示上下文存储、提取和遗忘机制的运行情况
"""

import time
import json
import matplotlib.pyplot as plt
import numpy as np
from datetime import datetime
from main import FinanceKnowledgeBase

def run_context_management_demo():
    """
    运行上下文管理功能演示
    """
    print("=== 上下文管理功能演示 ===")
    print("此脚本将演示上下文的添加、获取和遗忘机制")
    print("="*50)
    
    # 初始化知识库
    kb = FinanceKnowledgeBase()
    conversation_id = f"context_demo_{int(time.time())}"
    
    print(f"\n使用对话ID: {conversation_id}")
    print("开始多轮对话测试...")
    
    # 测试数据
    test_questions = [
        ("查询我的账户余额", "account_balance_query"),
        ("我的账户是123456789", "account_number_provided"),
        ("最近的一笔交易是什么", "transaction_query"),
        ("2023年10月的交易记录有哪些", "transaction_history_query"),
        ("分析这些交易是否有异常", "account_analysis"),
        ("现在我想申请贷款", "loan_application"),  # 意图切换
        ("贷款需要什么条件", "loan_inquiry"),
        ("利率是多少", "loan_rate_query"),
        ("回到之前的账户问题", "account_balance_query"),  # 切回之前的意图
        ("还有其他费用吗", "loan_fee_query"),
        ("信用卡额度可以提高吗", "credit_card_query"),  # 再次切换意图
        ("提升额度需要什么资料", "credit_card_inquiry"),
        ("总结一下我们的对话", "summary_request")
    ]
    
    # 统计数据
    context_sizes = []
    importance_scores = []
    
    # 运行多轮对话
    for i, (question, expected_intent) in enumerate(test_questions):
        print(f"\n=== 轮次 {i+1} ===")
        print(f"用户: {question}")
        print(f"预期意图: {expected_intent}")
        
        # 执行查询
        result = kb.smart_query(question, conversation_id)
        
        # 获取当前上下文
        current_context = kb.context_manager.get_context(conversation_id)
        
        # 打印上下文信息
        print(f"\n当前上下文大小: {len(current_context)}")
        context_sizes.append(len(current_context))
        
        # 打印最后添加的上下文项的重要性分数
        if current_context:
            importance_score = current_context[-2].get('importance_score', 'N/A')
            print(f"用户查询重要性分数: {importance_score}")
            if isinstance(importance_score, float):
                importance_scores.append(importance_score)
        
        # 获取对话统计信息
        stats = kb.context_manager.get_conversation_statistics(conversation_id)
        print(f"\n对话统计信息:")
        print(f"- 总上下文项数: {stats.get('total_items', 0)}")
        print(f"- 已遗忘项数: {stats.get('forgotten_items', 0)}")
        print(f"- 平均重要性分数: {stats.get('average_importance', 0):.4f}")
        
        # 为了演示时间衰减效果，每隔3轮等待2秒
        if (i + 1) % 3 == 0:
            print("\n等待2秒，模拟时间流逝...")
            time.sleep(2)
    
    # 生成图表
    generate_visualizations(context_sizes, importance_scores)
    
    print("\n=== 演示完成 ===")
    print(f"对话ID: {conversation_id}")
    print("您可以查看生成的图表来分析上下文管理的行为")

def generate_visualizations(context_sizes, importance_scores):
    """
    生成可视化图表
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # 创建图表
    plt.figure(figsize=(12, 8))
    
    # 图表1: 上下文大小随轮次变化
    plt.subplot(2, 1, 1)
    plt.plot(range(1, len(context_sizes) + 1), context_sizes, marker='o', linestyle='-', color='#3498db')
    plt.title('上下文大小随轮次变化')
    plt.xlabel('对话轮次')
    plt.ylabel('上下文项数')
    plt.grid(True, linestyle='--', alpha=0.7)
    
    # 图表2: 重要性分数分布
    plt.subplot(2, 1, 2)
    if importance_scores:
        plt.hist(importance_scores, bins=10, color='#e74c3c', edgecolor='black', alpha=0.7)
        plt.title('上下文项重要性分数分布')
        plt.xlabel('重要性分数')
        plt.ylabel('频率')
        plt.grid(True, linestyle='--', alpha=0.7)
    else:
        plt.text(0.5, 0.5, '没有重要性分数数据', ha='center', va='center', transform=plt.gca().transAxes)
    
    plt.tight_layout()
    
    # 保存图表
    chart_path = f"context_management_demo_{timestamp}.png"
    plt.savefig(chart_path)
    plt.close()
    
    print(f"\n图表已保存: {chart_path}")

def test_forgetting_mechanism():
    """
    测试遗忘机制的工作原理
    """
    print("\n=== 遗忘机制测试 ===")
    
    # 初始化知识库
    kb = FinanceKnowledgeBase()
    # 创建一个具有小max_context_length的上下文管理器进行测试
    test_context_manager = kb.context_manager.__class__(
        importance_threshold=0.3,  # 低阈值，更容易遗忘
        max_context_length=5,      # 小容量，更快触发遗忘
        context_length_threshold=10 # 触发遗忘的阈值
    )
    
    conversation_id = "forgetting_test"
    
    print(f"测试参数:")
    print(f"- 重要性阈值: 0.3")
    print(f"- 最大上下文长度: 5")
    print(f"- 触发阈值: 10")
    
    # 添加大量上下文项，部分具有低重要性
    for i in range(15):
        importance = 0.2 if i % 3 == 0 else 0.7  # 1/3的项设置为低重要性
        item_type = "user_query" if i % 2 == 0 else "system_response"
        
        # 添加上下文项
        test_context_manager.add_context_item(
            conversation_id=conversation_id,
            content=f"测试内容_{i}，{'低重要性' if importance < 0.5 else '高重要性'}",
            item_type=item_type,
            entity_types=["low_importance"] if importance < 0.5 else ["high_importance"],  # 使用entity_types间接控制重要性
            current_intent="general_query"
        )
        
        # 直接修改最后添加的上下文项的重要性分数用于测试
        if test_context_manager.conversations[conversation_id]:
            last_item = test_context_manager.conversations[conversation_id][-1]
            last_item['importance_score'] = importance
    
    # 获取最终上下文
    final_context = test_context_manager.get_context(conversation_id)
    stats = test_context_manager.get_conversation_statistics(conversation_id)
    
    print(f"\n遗忘测试结果:")
    print(f"- 添加的上下文项: 15")
    print(f"- 最终上下文大小: {len(final_context)}")
    print(f"- 遗忘的上下文项: {stats.get('forgotten_items', 0)}")
    print(f"\n最终上下文中的项:")
    for i, item in enumerate(final_context):
        print(f"  {i+1}. [{item.get('type', 'unknown')}] {item.get('content', '').split(',')[0]}... (重要性: {item.get('importance_score', 'N/A')})")
    
    print("\n注意: 应该只保留重要性较高的上下文项")

def test_intent_based_filtering():
    """
    测试基于意图的上下文过滤
    """
    print("\n=== 基于意图的上下文过滤测试 ===")
    
    # 初始化知识库
    kb = FinanceKnowledgeBase()
    conversation_id = "intent_filtering_test"
    
    # 添加不同意图的上下文
    test_data = [
        ("我的账户余额是多少？", "account_balance", "user_query"),
        ("您的账户余额为10000元", "account_balance", "system_response"),
        ("我想转账5000元", "transfer", "user_query"),
        ("请提供转账目标账户", "transfer", "system_response"),
        ("目标账户是987654321", "transfer", "user_query"),
        ("转账成功", "transfer", "system_response"),
        ("信用卡额度是多少？", "credit_card", "user_query"),
        ("您的信用卡额度为50000元", "credit_card", "system_response")
    ]
    
    # 添加所有上下文项
    for content, intent, item_type in test_data:
        kb.context_manager.add_context_item(
            conversation_id=conversation_id,
            content=content,
            item_type=item_type,
            current_intent=intent
        )
    
    # 获取不同意图的上下文
    all_context = kb.context_manager.get_context(conversation_id)
    account_context = kb.context_manager.get_context(conversation_id, current_intent="account_balance")
    transfer_context = kb.context_manager.get_context(conversation_id, current_intent="transfer")
    credit_context = kb.context_manager.get_context(conversation_id, current_intent="credit_card")
    
    print(f"\n总上下文项数: {len(all_context)}")
    print(f"账户余额相关上下文项数: {len(account_context)}")
    print(f"转账相关上下文项数: {len(transfer_context)}")
    print(f"信用卡相关上下文项数: {len(credit_context)}")
    
    print(f"\n账户余额相关上下文:")
    for item in account_context:
        print(f"  [{item.get('type', 'unknown')}] {item.get('content', '')}")
    
    print("\n注意: 基于意图的过滤应该只返回与指定意图相关的上下文项")

if __name__ == "__main__":
    # 运行完整的上下文管理演示
    try:
        print("上下文管理功能测试工具")
        print("该工具演示如何运行上下文管理相关功能并生成可视化结果")
        print("="*50)
        
        # 首先运行遗忘机制测试
        test_forgetting_mechanism()
        
        # 运行意图过滤测试
        test_intent_based_filtering()
        
        # 运行完整的上下文管理演示
        run_context_management_demo()
        
        print("\n=== 运行指令总结 ===")
        print("1. 运行此测试脚本: python test_context_management.py")
        print("2. 运行交互式问答系统: python main.py")
        print("3. 检查生成的图表文件以查看上下文管理的可视化结果")
        
    except Exception as e:
        print(f"运行测试时出错: {str(e)}")
        import traceback
        traceback.print_exc()