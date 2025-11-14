import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import SVC
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.metrics import classification_report, accuracy_score, precision_score, recall_score, f1_score
import joblib
import os
import jieba
import jieba.analyse

class TextClassifier:
    def __init__(self, model_path=None, custom_dict_path=None):
        self.model_path = model_path
        self.custom_dict_path = custom_dict_path
        
        # 初始化jieba分词器
        self._init_jieba()
        
        # 使用自定义分词器的TF-IDF向量化器
        self.vectorizer = TfidfVectorizer(
            max_features=5000, 
            ngram_range=(1, 2),
            tokenizer=self._jieba_tokenize,
            analyzer='word',
            token_pattern=None
        )
        self.classifier = RandomForestClassifier(n_estimators=100, random_state=42)
        self.is_trained = False
        
        # 财务文档分类标签
        self.categories = {
            'accounting_subject': '会计科目',
            'internal_account': '内部户管理', 
            'general_ledger': '总账管理',
            'suspense_account': '挂销账处理',
            'tax_business': '税务业务',
            'year_end': '年终决算',
            'other': '其他'
        }
    
    def _init_jieba(self):
        """初始化jieba分词器，添加财务专业词汇"""
        # 添加财务专业词汇
        finance_words = [
            '会计科目', '内部户', '总账', '挂销账', '税务业务', '年终决算',
            '科目号', '核心银行系统', '经济活动', '内部户控制表', '历史余额',
            '历史交易', '准实时', '加工方式', '会计要素', '核算项目', '审批流程',
            '账户余额', '企业所得税'
        ]
        
        # 加载自定义词典（如果提供）
        if self.custom_dict_path and os.path.exists(self.custom_dict_path):
            jieba.load_userdict(self.custom_dict_path)
            print(f"已加载自定义词典: {self.custom_dict_path}")
        
        # 添加专业词汇
        for word in finance_words:
            jieba.add_word(word)
    
    def _jieba_tokenize(self, text):
        """使用jieba进行中文分词"""
        # 移除多余空格
        text = ' '.join(text.split())
        # 使用jieba分词并返回词语列表
        return [word for word in jieba.cut(text) if word.strip()]
    
    def train(self, texts, labels, do_cv=False, cv_folds=5):
        """训练分类模型
        
        Args:
            texts: 训练文本列表
            labels: 对应标签列表
            do_cv: 是否执行交叉验证
            cv_folds: 交叉验证的折数
        """
        # 文本向量化
        X = self.vectorizer.fit_transform(texts)
        
        # 执行交叉验证（如果需要）
        if do_cv:
            # 检查并调整交叉验证折数，确保不超过每个类别的样本数量
            from collections import Counter
            label_counts = Counter(labels)
            min_samples_per_class = min(label_counts.values())
            
            if cv_folds > min_samples_per_class:
                adjusted_folds = min_samples_per_class
                print(f"警告: 交叉验证折数 {cv_folds} 超过了部分类别的样本数量 {min_samples_per_class}")
                print(f"已自动调整为 {adjusted_folds} 折交叉验证")
                cv_folds = adjusted_folds
            elif min_samples_per_class < 2:
                print(f"警告: 部分类别的样本数量少于2，无法进行交叉验证")
                print(f"样本分布: {label_counts}")
                print("跳过交叉验证步骤")
                do_cv = False
            
            if do_cv:
                print(f"执行{cv_folds}折交叉验证...")
                cv_results = self._cross_validate(X, labels, cv_folds)
                print("交叉验证结果:")
                print(f"平均准确率: {cv_results['accuracy']:.4f}")
                print(f"平均精确率: {cv_results['precision']:.4f}")
                print(f"平均召回率: {cv_results['recall']:.4f}")
                print(f"平均F1分数: {cv_results['f1']:.4f}")
        
        # 训练分类器
        self.classifier.fit(X, labels)
        self.is_trained = True
        
        # 保存模型
        if self.model_path:
            self.save_model()
            print(f"模型已保存至: {self.model_path}")
    
    def _cross_validate(self, X, y, cv_folds=5):
        """执行分层K折交叉验证
        
        Args:
            X: 特征矩阵
            y: 标签向量
            cv_folds: 交叉验证的折数
            
        Returns:
            包含各项评估指标的字典
        """
        # 使用分层K折交叉验证，确保每个折中的类别分布与原始数据一致
        skf = StratifiedKFold(n_splits=cv_folds, shuffle=True, random_state=42)
        
        # 计算各项指标
        accuracy_scores = cross_val_score(self.classifier, X, y, cv=skf, scoring='accuracy')
        precision_scores = cross_val_score(self.classifier, X, y, cv=skf, scoring='precision_weighted')    
        recall_scores = cross_val_score(self.classifier, X, y, cv=skf, scoring='recall_weighted')
        f1_scores = cross_val_score(self.classifier, X, y, cv=skf, scoring='f1_weighted')
        
        return {
            'accuracy': accuracy_scores.mean(),
            'precision': precision_scores.mean(),
            'recall': recall_scores.mean(),
            'f1': f1_scores.mean()
        }
    
    def predict(self, texts):
        """预测文本类别"""
        if not self.is_trained:
            raise ValueError("模型尚未训练")
        
        X = self.vectorizer.transform(texts)
        predictions = self.classifier.predict(X)
        
        return [self.categories.get(pred, '其他') for pred in predictions]
    
    def predict_proba(self, texts):
        """预测概率"""
        X = self.vectorizer.transform(texts)
        return self.classifier.predict_proba(X)
    
    def evaluate(self, texts, labels):
        """评估模型性能
        
        Args:
            texts: 测试文本列表
            labels: 真实标签列表
            
        Returns:
            包含评估指标的字典和分类报告
        """
        if not self.is_trained:
            raise ValueError("模型尚未训练")
        
        X = self.vectorizer.transform(texts)
        predictions = self.classifier.predict(X)
        
        # 计算各项指标
        accuracy = accuracy_score(labels, predictions)
        precision = precision_score(labels, predictions, average='weighted')
        recall = recall_score(labels, predictions, average='weighted')
        f1 = f1_score(labels, predictions, average='weighted')
        
        # 生成分类报告
        report = classification_report(labels, predictions, target_names=list(self.categories.values()))
        
        metrics = {
            'accuracy': accuracy,
            'precision': precision,
            'recall': recall,
            'f1': f1
        }
        
        return metrics, report
    
    def save_model(self):
        """保存模型"""
        if self.model_path:
            joblib.dump({
                'vectorizer': self.vectorizer,
                'classifier': self.classifier
            }, self.model_path)
    
    def load_model(self):
        """加载模型"""
        if self.model_path and os.path.exists(self.model_path):
            model_data = joblib.load(self.model_path)
            self.vectorizer = model_data['vectorizer']
            self.classifier = model_data['classifier']
            self.is_trained = True

# 训练数据生成（示例）
def generate_training_data():
    """生成训练数据（实际应用中应从标注数据加载）"""
    training_data = [
        # 会计科目相关
        ("会计科目按照经济业务的内容和经济管理的要求进行分类", "accounting_subject"),
        ("科目号由4-8位数字型字符组成", "accounting_subject"),
        
        # 内部户管理相关
        ("内部户是指在核心银行系统中用于核算各级机构内部经济活动", "internal_account"),
        ("内部户控制表需要预先设置", "internal_account"),
        
        # 总账管理相关
        ("总账管理包括总账历史余额查询、总账历史交易查询", "general_ledger"),
        ("系统提供准实时的总账加工方式", "general_ledger"),
        
        # 更多训练数据...
    ]
    
    texts = [data[0] for data in training_data]
    labels = [data[1] for data in training_data]
    
    return texts, labels