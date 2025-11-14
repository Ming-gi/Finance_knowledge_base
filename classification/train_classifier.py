import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from classification.text_classifier import TextClassifier

# 创建分类器实例
model_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'models', 'finance_classifier.pkl')

# 确保模型目录存在
os.makedirs(os.path.dirname(model_path), exist_ok=True)

# 创建分类器（支持自定义词典）
custom_dict_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'finance_dict.txt')
classifier = TextClassifier(model_path=model_path, custom_dict_path=custom_dict_path)

# 扩充训练数据，确保每个类别有足够样本
def generate_training_data():
    """生成扩充的训练数据"""
    training_data = [
        # 会计科目相关
        ("会计科目按照经济业务的内容和经济管理的要求进行分类", "accounting_subject"),
        ("科目号由4-8位数字型字符组成", "accounting_subject"),
        ("会计科目是对会计要素的具体内容进行分类核算的项目", "accounting_subject"),
        ("资产类科目包括流动资产和非流动资产", "accounting_subject"),
        ("负债类科目反映企业的债务情况", "accounting_subject"),
        ("所有者权益类科目包括实收资本和资本公积", "accounting_subject"),
        
        # 内部户管理相关
        ("内部户是指在核心银行系统中用于核算各级机构内部经济活动", "internal_account"),
        ("内部户控制表需要预先设置", "internal_account"),
        ("内部户的开立需要遵循审批流程", "internal_account"),
        ("内部户资金往来需要严格记录", "internal_account"),
        ("内部户定期核对是财务管理的重要环节", "internal_account"),
        ("内部户余额调节表需要按月编制", "internal_account"),
        
        # 总账管理相关
        ("总账管理包括总账历史余额查询、总账历史交易查询", "general_ledger"),
        ("系统提供准实时的总账加工方式", "general_ledger"),
        ("总账系统提供了账户余额查询功能", "general_ledger"),
        ("总账是记录企业全部经济业务的账簿", "general_ledger"),
        ("总账与明细账需要定期核对确保一致性", "general_ledger"),
        ("总账能够提供企业整体财务状况", "general_ledger"),
        
        # 税务业务相关
        ("企业所得税需要按时申报缴纳", "tax_business"),
        ("增值税专用发票需要妥善保管", "tax_business"),
        ("税务筹划能够合法降低企业税负", "tax_business"),
        ("纳税申报期限是每月15日前", "tax_business"),
        ("税务审计需要准备完整的财务资料", "tax_business"),
        ("税务优惠政策需要及时了解和申请", "tax_business"),
        
        # 年终决算相关
        ("年终决算是财务年度结束前的重要工作", "year_end"),
        ("年终决算需要对全年账务进行清查和核对", "year_end"),
        ("资产负债表是年终决算的重要报表", "year_end"),
        ("利润表反映企业全年经营成果", "year_end"),
        ("现金流量表展示企业资金流动情况", "year_end"),
        ("年终决算报告需要经过审计确认", "year_end"),
        
        # 挂销账处理相关
        ("挂销账处理需要严格按照流程进行审批", "suspense_account"),
        ("挂账款项需要定期清理避免长期挂账", "suspense_account"),
        ("挂销账凭证需要注明详细原因", "suspense_account"),
        ("挂账期限一般不超过三个月", "suspense_account"),
        ("挂销账记录需要完整归档保存", "suspense_account"),
        ("异常挂账情况需要及时上报处理", "suspense_account"),
        
        # 其他类别
        ("办公用品采购需要填写申请单", "other"),
        ("员工差旅费报销需要提供发票", "other"),
        ("会议纪要需要参会人员签字确认", "other"),
    ]
    
    texts = [data[0] for data in training_data]
    labels = [data[1] for data in training_data]
    
    return texts, labels

print("正在生成训练数据...")
# 生成训练数据
texts, labels = generate_training_data()
print(f"生成了 {len(texts)} 条训练数据")
# 显示类别分布
from collections import Counter
label_counts = Counter(labels)
print(f"类别分布: {label_counts}")

print("\n开始训练模型...")
# 训练模型（启用交叉验证）
classifier.train(texts, labels, do_cv=True, cv_folds=5)
print("模型训练完成！")

print("\n测试模型预测功能...")
# 测试预测
test_texts = [
    "会计科目是对会计要素的具体内容进行分类核算的项目",
    "内部户的开立需要遵循审批流程",
    "总账系统提供了账户余额查询功能",
    "企业所得税需要按时申报缴纳",
    "年终决算是财务年度结束前的重要工作",
    "挂销账处理需要严格按照流程进行审批"
]

predictions = classifier.predict(test_texts)
print("\n预测结果:")
for text, pred in zip(test_texts, predictions):
    print(f"文本: {text}")
    print(f"预测类别: {pred}")
    # 分词结果展示
    print(f"分词结果: {' '.join(classifier._jieba_tokenize(text))}")
    print("---")

# 评估模型（使用相同的数据作为演示）
if texts:
    print("\n评估模型性能:")
    metrics, report = classifier.evaluate(texts, labels)
    print("\n性能指标:")
    print(f"准确率: {metrics['accuracy']:.4f}")
    print(f"精确率: {metrics['precision']:.4f}")
    print(f"召回率: {metrics['recall']:.4f}")
    print(f"F1分数: {metrics['f1']:.4f}")
    print("\n详细分类报告:")
    print(report)