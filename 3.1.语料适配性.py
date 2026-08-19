# -*- coding: utf-8 -*-
"""
语料适配性检验（围绕100个AI金融关键词）
Python 3.14 兼容，无 matplotlib/fonttools 依赖
"""

import os
import re
import pandas as pd
import jieba
from collections import Counter
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# ==================== 配置 ====================
CORPUS_DIR = "./corpus"
PRODUCT_EXCEL = "./产品页爬取.xlsx"
STOPWORDS_FILE = "./stopwords.txt"

# ==================== 你的100个AI金融关键词（直接复制报告里的） ====================
AI_KEYWORDS = [
    # 算力与数据基座（20个）
    "算力", "算法", "神经网络", "深度学习", "机器学习", "知识图谱", "算力调度", "边缘计算",
    "云原生", "算力中心", "异构算力", "数据治理", "数据湖", "联邦学习", "隐私计算", "GPU",
    "NPU", "分布式计算", "量子计算", "数据要素",
    # 大模型与核心技术（20个）
    "大语言模型", "LLM", "AGI", "生成式AI", "多模态", "AIGC", "预训练", "微调",
    "提示词工程", "Prompt", "NLP", "自然语言处理", "计算机视觉", "CV", "语音识别",
    "语义理解", "文本生成", "图像生成", "意图识别", "强化学习", "知识蒸馏", "具身智能",
    # 金融AI应用场景（20个）
    "智能投顾", "智能风控", "智能客服", "AI投研", "量化交易", "自动化审批", "智能营销",
    "精准营销", "智能理赔", "智能反欺诈", "智能质检", "智能催收", "合规审查", "智能清算",
    "智能柜台", "智能支付", "刷脸支付", "自动化交易", "千人千面", "智能管家",
    # 前沿交互与数字终端（20个）
    "虚拟数字人", "3D数字人", "数字员工", "超级员工", "语音机器人", "交互终端",
    "多模态交互", "元宇宙", "Web3.0", "空间计算", "全息网点", "智能机具", "智能物联",
    "AIoT", "鸿蒙原生", "数字人民币", "脑机接口", "智能穿戴", "边缘推理", "无感支付",
    # 智能运维与安全（20个）
    "智能运维", "AIOps", "自动化测试", "智能巡检", "根因分析", "故障自愈", "AI代码助手",
    "Copilot", "研发效能", "零信任", "数据安全", "态势感知", "深度伪造检测", "Deepfake",
    "生物识别", "密码学", "抗量子密码", "漏洞挖掘", "异常检测", "智能鉴真", "风险预警"
]

# =============================================

# ---------- 停用词 ----------
def load_stopwords(filepath):
    if os.path.exists(filepath):
        with open(filepath, 'r', encoding='utf-8') as f:
            return set(line.strip() for line in f)
    return set(['的', '了', '在', '是', '我', '有', '和', '就', '不', '人', '都',
                '一', '一个', '上', '也', '很', '到', '说', '要', '去', '你',
                '会', '着', '没有', '看', '好', '自己', '这', '那', '它', '他'])

stopwords = load_stopwords(STOPWORDS_FILE)

# ---------- 读取数据 ----------
def read_corpus(folder):
    texts = []
    if not os.path.exists(folder):
        print(f"❌ 找不到 {folder}")
        return ""
    for fname in os.listdir(folder):
        if fname.endswith('.txt'):
            with open(os.path.join(folder, fname), 'r', encoding='utf-8') as f:
                texts.append(f.read())
    return " ".join(texts)

def read_product(excel_path):
    if not os.path.exists(excel_path):
        print(f"❌ 找不到 {excel_path}")
        return ""
    df = pd.read_excel(excel_path, engine='openpyxl')
    desc_col = None
    for col in df.columns:
        if '描述' in col or '说明' in col or '产品' in col:
            desc_col = col
            break
    if desc_col is None:
        desc_col = df.columns[0]
    return " ".join(df[desc_col].dropna().astype(str).tolist())

annual_raw = read_corpus(CORPUS_DIR)
product_raw = read_product(PRODUCT_EXCEL)

# ---------- 分词 ----------
def preprocess(text):
    text = re.sub(r'[^\u4e00-\u9fa5a-zA-Z0-9]', ' ', text)
    words = jieba.lcut(text)
    return [w for w in words if len(w) > 1 and w not in stopwords]

annual_words = preprocess(annual_raw)
product_words = preprocess(product_raw)
annual_str = " ".join(annual_words)
product_str = " ".join(product_words)

print(f"年报有效词数: {len(annual_words):,}")
print(f"产品有效词数: {len(product_words):,}")

# ========== 核心：围绕100个关键词的适配性检验 ==========
# 将关键词转为集合（去重）
kw_set = set(AI_KEYWORDS)
annual_set = set(annual_words)
product_set = set(product_words)

# 1. 关键词覆盖率
kw_in_annual = kw_set & annual_set
kw_in_product = kw_set & product_set
kw_in_both = kw_set & annual_set & product_set

print("\n" + "="*50)
print("【AI金融关键词在两类语料中的覆盖情况】")
print(f"  100个关键词总数: {len(kw_set)}")
print(f"  ❶ 出现在年报中的关键词数: {len(kw_in_annual)} ({len(kw_in_annual)/len(kw_set):.1%})")
print(f"  ❷ 出现在产品描述中的关键词数: {len(kw_in_product)} ({len(kw_in_product)/len(kw_set):.1%})")
print(f"  ❸ 同时在两类语料中出现的关键词数: {len(kw_in_both)} ({len(kw_in_both)/len(kw_set):.1%})")

# 2. 关键词词频统计（只看那些被覆盖到的关键词）
annual_kw_freq = {w: annual_words.count(w) for w in kw_in_annual}
product_kw_freq = {w: product_words.count(w) for w in kw_in_product}

# 计算平均出现次数
avg_annual_freq = sum(annual_kw_freq.values()) / len(annual_kw_freq) if annual_kw_freq else 0
avg_product_freq = sum(product_kw_freq.values()) / len(product_kw_freq) if product_kw_freq else 0

print(f"\n  ❹ 关键词在年报中的平均出现次数: {avg_annual_freq:.2f}")
print(f"  ❺ 关键词在产品描述中的平均出现次数: {avg_product_freq:.2f}")
print(f"  ❻ 词频比值（年报/产品）: {avg_annual_freq/avg_product_freq:.2f} 倍" if avg_product_freq > 0 else "  ❻ 比值: 产品无关键词出现")

# 3. Top 10 高频关键词（年报 vs 产品）
print("\n【年报中出现最多的 AI 关键词 Top 10】")
for w, f in sorted(annual_kw_freq.items(), key=lambda x: -x[1])[:10]:
    print(f"  {w}: {f}")

print("\n【产品描述中出现最多的 AI 关键词 Top 10】")
for w, f in sorted(product_kw_freq.items(), key=lambda x: -x[1])[:10]:
    print(f"  {w}: {f}")

# 4. 基于关键词集的TF-IDF语义方向一致性（用100个关键词作为词汇表）
vectorizer = CountVectorizer(vocabulary=kw_set)  # 仅用这100个词作为特征
try:
    sparse_matrix = vectorizer.fit_transform([annual_str, product_str])
    kw_tfidf_cos = cosine_similarity(sparse_matrix[0:1], sparse_matrix[1:2])[0][0]
    print(f"\n  ❼ 基于100个关键词的TF-IDF余弦相似度: {kw_tfidf_cos:.4f}")
except:
    kw_tfidf_cos = None
    print("\n  ⚠️ 关键词TF-IDF计算跳过（语料中可能无匹配）")

# ========== 导出结果 ==========
with open("adaptability_keyword_results.txt", "w", encoding="utf-8") as f:
    f.write("=== AI金融关键词语料适配性检验结果 ===\n\n")
    f.write(f"100个关键词中，年报覆盖率: {len(kw_in_annual)}/{len(kw_set)} ({len(kw_in_annual)/len(kw_set):.1%})\n")
    f.write(f"100个关键词中，产品覆盖率: {len(kw_in_product)}/{len(kw_set)} ({len(kw_in_product)/len(kw_set):.1%})\n")
    f.write(f"两类语料共有关键词: {len(kw_in_both)}/{len(kw_set)} ({len(kw_in_both)/len(kw_set):.1%})\n")
    f.write(f"关键词平均出现次数（年报）: {avg_annual_freq:.2f}\n")
    f.write(f"关键词平均出现次数（产品）: {avg_product_freq:.2f}\n")
    f.write(f"关键词TF-IDF余弦相似度: {kw_tfidf_cos:.4f}\n" if kw_tfidf_cos else "TF-IDF: 未计算\n")

print("\n✅ 结果已保存至 adaptability_keyword_results.txt")