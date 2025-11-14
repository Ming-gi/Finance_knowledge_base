# finance_knowledge_base/classification/model_trainer.py
"""
模型训练器
负责分类模型的训练和评估
"""

import logging
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score
import joblib

class ModelTrainer:
    """模型训练器类"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def train_and_evaluate(self, classifier, texts, labels, test_size=0.2, random_state=42):
        """训练并评估模型"""
        self.logger.info("开始训练分类模型...")
        
        # 分割训练测试集
        X_train, X_test, y_train, y_test = train_test_split(
            texts, labels, test_size=test_size, random_state=random_state, stratify=labels
        )
        
        self.logger.info(f"训练集大小: {len(X_train)}, 测试集大小: {len(X_test)}")
        
        # 训练模型
        classifier.train(X_train, y_train)
        
        # 评估模型
        y_pred = classifier.predict(X_test)
        accuracy = accuracy_score(y_test, y_pred)
        
        self.logger.info(f"模型准确率: {accuracy:.4f}")
        
        # 详细分类报告
        report = classification_report(y_test, y_pred, output_dict=True)
        
        return {
            'accuracy': accuracy,
            'classification_report': report,
            'train_size': len(X_train),
            'test_size': len(X_test)
        }
    
    def cross_validate(self, classifier, texts, labels, cv=5):
        """交叉验证（简化版）"""
        # 这里可以实现更复杂的交叉验证
        # 简化实现：使用多次随机分割
        results = []
        
        for i in range(cv):
            result = self.train_and_evaluate(
                classifier, texts, labels, 
                test_size=0.2, random_state=42+i
            )
            results.append(result)
        
        avg_accuracy = sum(r['accuracy'] for r in results) / len(results)
        
        self.logger.info(f"交叉验证平均准确率: {avg_accuracy:.4f}")
        
        return {
            'average_accuracy': avg_accuracy,
            'fold_results': results
        }