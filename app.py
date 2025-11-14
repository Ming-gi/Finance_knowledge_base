from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import os
import sys
from main import FinanceKnowledgeBase
import logging

# 配置日志
logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# 获取当前目录路径
current_dir = os.path.dirname(os.path.abspath(__file__))

# 创建Flask应用
app = Flask(__name__, static_folder=current_dir, static_url_path='/')
CORS(app)  # 启用CORS以允许前端访问

# 初始化财务知识库
try:
    kb = FinanceKnowledgeBase()
    logger.info("财务知识库初始化成功")
except Exception as e:
    logger.error(f"财务知识库初始化失败: {str(e)}")
    kb = None

@app.route('/')
def index():
    """提供前端HTML文件"""
    return send_from_directory('.', '11.html')

@app.route('/api/query', methods=['POST'])
def query_api():
    """API查询接口"""
    if kb is None:
        return jsonify({
            'answer': '系统初始化失败，请检查服务日志',
            'source': '系统错误'
        }), 500
    
    try:
        data = request.get_json()
        if not data or 'question' not in data:
            return jsonify({
                'answer': '请求参数错误，请提供question字段',
                'source': '请求错误'
            }), 400
        
        question = data['question'].strip()
        if not question:
            return jsonify({
                'answer': '问题不能为空',
                'source': '请求错误'
            }), 400
        
        # 获取对话ID，如果未提供则使用默认值
        conversation_id = data.get('conversation_id', 'default_conversation')
        
        logger.info(f"收到查询: {question} (对话ID: {conversation_id})")
        
        # 使用智能查询方法处理问题，传入对话ID
        result = kb.smart_query(question, conversation_id)
        
        # 构建响应
        response = {
            'answer': result.get('answer', '无法生成回答'),
            'source': result.get('source', '知识库'),
            'conversation_id': conversation_id
        }
        
        logger.info(f"查询完成，返回结果")
        return jsonify(response)
    
    except Exception as e:
        logger.error(f"查询处理错误: {str(e)}")
        return jsonify({
            'answer': f'处理查询时发生错误: {str(e)}',
            'source': '系统错误'
        }), 500

@app.route('/api/health')
def health_check():
    """健康检查接口"""
    return jsonify({
        'status': 'healthy',
        'knowledge_base_initialized': kb is not None
    })

if __name__ == '__main__':
    # 确保知识库已构建
    if kb and not os.listdir(kb.config.VECTOR_DB_DIR):
        logger.info("向量数据库为空，开始构建知识库...")
        kb.build_knowledge_base("data/finance_docs/")
    
    logger.info("启动Flask服务器...")
    app.run(host='0.0.0.0', port=5000, debug=True)