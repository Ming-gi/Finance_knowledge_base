#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
财务知识库测试脚本
用于交互式地向财务知识库提问并查看回答
"""

import os
import sys
from main import FinanceKnowledgeBase

def clear_screen():
    """清屏函数"""
    os.system('cls' if os.name == 'nt' else 'clear')

def print_banner():
    """打印程序标题"""
    banner = """
    =======================================
        财务知识库测试系统
    =======================================
    输入问题进行查询，输入 'exit' 或 'quit' 退出
    =======================================
    """
    print(banner)

def print_menu():
    """打印主菜单"""
    menu = """
    请选择操作:
    1. 查询知识库
    2. 重新构建知识库（当更换文档后使用）
    3. 查看向量数据库内容
    4. 退出
    """
    print(menu)

def rebuild_knowledge_base(kb):
    """重新构建知识库"""
    print("\n开始重新构建知识库...")
    try:
        kb.build_knowledge_base("data/finance_docs/", overwrite=True)
        print("\n✓ 知识库重新构建成功！")
    except Exception as e:
        print(f"\n✗ 知识库重新构建失败: {str(e)}")

def view_vector_database(kb):
    """查看向量数据库内容"""
    print("\n查看向量数据库内容...")
    try:
        # 获取文档数量
        doc_count = kb.vector_db.get_collection_stats()
        print(f"\n向量数据库中的文档总数: {doc_count}")
        
        # 询问用户要查看多少条记录
        while True:
            try:
                user_input = input("\n请输入要查看的记录数量（输入0表示查看全部）: ")
                limit = int(user_input)
                if limit < 0:
                    print("请输入非负整数")
                    continue
                break
            except ValueError:
                print("请输入有效的数字")
        
        # 获取文档
        limit = None if limit == 0 else limit
        documents = kb.vector_db.get_all_documents(limit=limit)
        
        # 询问用户是否查看完整内容
        view_full_content = input("\n是否查看完整文档内容？(y/n): ").lower() == 'y'
        
        # 显示文档内容
        print(f"\n正在显示 {len(documents)} 条文档记录:")
        print("=" * 80)
        
        for i, doc in enumerate(documents, 1):
            print(f"\n[{i}/{len(documents)}] 文档ID: {doc['id']}")
            print(f"元数据: {doc['metadata']}")
            print("内容:")
            
            # 根据用户选择显示内容
            if len(doc['content']) > 200 and not view_full_content:
                # 默认只显示前200个字符
                print(f"{doc['content'][:200]}...")
                # 提供查看完整内容的选项
                show_full = input("  显示完整内容？(y/n): ").lower() == 'y'
                if show_full:
                    print(f"{doc['content']}")
            else:
                # 显示完整内容
                print(doc['content'])
            
            print("-" * 80)
            
            # 每显示5条记录就询问是否继续
            if i % 5 == 0 and i < len(documents):
                user_input = input("\n继续查看下5条记录？(y/n): ")
                if user_input.lower() != 'y':
                    break
                    
    except Exception as e:
        print(f"\n✗ 查看向量数据库失败: {str(e)}")

def query_knowledge_base(kb):
    """查询知识库交互"""
    print("\n进入查询模式，输入问题进行查询，输入 'back' 返回主菜单")
    while True:
        question = input("\n请输入您的问题: ").strip()
        
        # 返回主菜单
        if question.lower() in ['back', '返回']:
            break
        
        # 跳过空输入
        if not question:
            continue
        
        print("\n正在查询，请稍候...")
        try:
            # 执行查询
            result = kb.query(question)
            
            # 显示结果
            print("\n" + "="*60)
            print(f"问题: {result['question']}")
            print("回答:")
            print(result['answer'])
            print("="*60)
            
        except Exception as e:
            print(f"\n查询过程中发生错误: {str(e)}")
            print("请检查您的问题并重试")

def test_knowledge_base():
    """测试财务知识库"""
    # 清屏并显示标题
    clear_screen()
    print_banner()
    
    try:
        # 初始化财务知识库
        print("正在加载财务知识库...")
        kb = FinanceKnowledgeBase()
        
        # 检查向量数据库是否已存在，存在则跳过构建
        vector_db_path = kb.config.VECTOR_DB_DIR
        if not os.path.exists(vector_db_path) or not os.listdir(vector_db_path):
            print("首次运行，开始构建知识库...")
            kb.build_knowledge_base("data/finance_docs/")
        else:
            print("向量数据库已存在")
        
        print("知识库加载完成，准备就绪！\n")
        
        # 主循环
        while True:
            print_menu()
            choice = input("请输入选择 (1-4): ").strip()
            
            if choice == '1':
                # 查询知识库
                query_knowledge_base(kb)
            elif choice == '2':
                # 重新构建知识库
                rebuild_knowledge_base(kb)
            elif choice == '3':
                # 查看向量数据库内容
                view_vector_database(kb)
            elif choice == '4':
                # 退出
                print("\n感谢使用财务知识库测试系统，再见！")
                break
            else:
                print("\n无效的选择，请重新输入")
                input("按Enter键继续...")
                clear_screen()
                print_banner()
    
    except Exception as e:
        print(f"\n系统初始化失败: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    try:
        test_knowledge_base()
    except KeyboardInterrupt:
        print("\n\n程序被用户中断，退出")
        sys.exit(0)