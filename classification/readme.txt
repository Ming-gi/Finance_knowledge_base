finance_knowledge_base/
├── classification/      # 文本分类模块
│   ├── text_classifier.py    # 文本分类器
│   ├── model_trainer.py      # 模型训练器
│   ├── train_classifier.py   # 分类器训练脚本
│   └── models/               # 分类模型存储
│       └── finance_classifier.pkl  # 财务文本分类模型

各文件的简短功能说明：
1. text_classifier.py - 实现TextClassifier类，负责文本分类核心功能，包括训练、预测和评估。
2. model_trainer.py - 提供ModelTrainer类，管理模型训练和评估流程，支持交叉验证。
3. train_classifier.py - 训练脚本，生成训练数据并调用TextClassifier进行模型训练与评估。
4. models/finance_classifier.pkl - 存储训练好的财务文本分类模型，包含向量化器和分类器组件。