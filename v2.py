import pandas as pd
import re
import random

# 设置随机种子，以便结果可复现（可不设）
random.seed(42)

# ====================== 1. 读取清洗后的原始数据 ======================
# 请确保文件路径正确，如果与脚本同目录，可直接用文件名
file_path = "岗位数据新版2024-2026_cleaned.xlsx"
df = pd.read_excel(file_path, sheet_name=0)  # 假设数据在第一个sheet

# 检查必要的列是否存在
required_cols = ['招聘岗位', '最低月薪', '最高月薪', '工作城市', '职位描述', '学历要求', '要求经验']
for col in required_cols:
    if col not in df.columns:
        raise KeyError(f"Excel 中缺少列：{col}，请确认列名是否一致。")

# ====================== 2. 定义解析函数 ======================

def extract_skills(desc):
    """
    从职位描述中提取硬技能、软技能和AI相关技术栈。
    返回三个字符串，用逗号分隔。
    """
    if not isinstance(desc, str):
        return "", "", "无"
    
    desc_lower = desc.lower()
    
    # ---- 硬技能关键词（技术、工具、方法、专业术语） ----
    hard_keywords = [
        'java', 'python', 'c++', 'c#', 'c/c++', 'golang', 'go', 'ruby', 'php', 'perl', 'scala',
        'spring', 'springboot', 'springcloud', 'mybatis', 'hibernate', 'struts', 'dubbo',
        'linux', 'unix', 'aix', 'windows', 'shell', 'bash', 'script',
        'sql', 'mysql', 'oracle', 'db2', 'postgresql', 'sqlserver', 'nosql', 'mongodb', 'redis',
        'hadoop', 'spark', 'flink', 'kafka', 'rabbitmq', 'activemq', 'rocketmq',
        'nginx', 'tomcat', 'weblogic', 'websphere', 'jboss', 'tuxedo',
        'docker', 'kubernetes', 'k8s', 'openshift', 'mesos',
        '云计算', '虚拟化', 'vmware', 'xen', 'kvm',
        'sap', 'abap', 'salesforce', 'siebel', 'peoplesoft',
        '金融', '证券', '银行', '风控', '信贷', '核心系统', '支付', '结算', '会计', '财务',
        'ie', '精益', '六西格玛', '项目管理', 'pmp', '敏捷', 'scrum',
        'cognos', 'tableau', 'power bi', 'finebi', '帆软', 'etl', '数据仓库', '数据建模',
        '嵌入式', '单片机', 'fpga', 'dsp', 'arm', 'rtos', '单片机',
        '网络', '路由', '交换', '防火墙', 'tcp/ip', 'http',
        'python', 'r', 'matlab', 'spss', 'sas',
        'ai', '人工智能', '机器学习', '深度学习', '自然语言', 'nlp', 'cv', '图像处理', 'ocr',
        'tensorflow', 'pytorch', 'caffe', 'mxnet', 'paddlepaddle',
        'keras', 'opencv', 'scikit-learn', 'huggingface',
        'llm', '大模型', 'gpt', 'transformer', 'bert', 'gpt-3', 'gpt-4', 'chatgpt',
        'langchain', 'vector', 'embedding', '微调', 'fine-tune', 'agent', 'rag'
    ]
    
    # ---- 软技能关键词（沟通、协作、态度、管理能力等） ----
    soft_keywords = [
        '沟通', '交流', '表达', '讲解', '谈判', '协调', '协作', '团队', '合作',
        '抗压', '压力', '适应', '主动', '积极', '乐观', '热忱', '激情',
        '学习', '钻研', '分析', '逻辑', '归纳', '总结',
        '服务意识', '客户', '用户', '体验',
        '责任', '敬业', '诚信', '细心', '耐心', '严谨',
        '管理', '领导', '组织', '计划', '执行', '推进',
        '英语', '日语', '普通话', '流利', '书面', '口语', '读写',
        '汇报', '文档', '写作', '策划', '演讲', '宣讲'
    ]
    
    # ---- AI相关技术栈（如果描述中出现，单独列出，同时也可能在硬技能中重复，但保留） ----
    ai_keywords = [
        'ai', '人工智能', '机器学习', '深度学习', '自然语言', 'nlp', 'cv', '图像处理', 'ocr',
        'tensorflow', 'pytorch', 'caffe', 'mxnet', 'paddlepaddle',
        'keras', 'opencv', 'scikit-learn', 'huggingface',
        'llm', '大模型', 'gpt', 'transformer', 'bert', 'gpt-3', 'gpt-4', 'chatgpt',
        'langchain', 'vector', 'embedding', '微调', 'fine-tune', 'agent', 'rag',
        '生成式', 'aigc', 'stable diffusion', 'diffusion'
    ]
    
    hard_found = []
    for kw in hard_keywords:
        # 使用单词边界避免误匹配（部分关键词如'go'会匹配到'golang'，暂时保留简单匹配）
        # 简单起见，直接包含即可
        if kw in desc_lower:
            hard_found.append(kw)
    
    soft_found = []
    for kw in soft_keywords:
        if kw in desc_lower:
            soft_found.append(kw)
    
    ai_found = []
    for kw in ai_keywords:
        if kw in desc_lower:
            ai_found.append(kw)
    
    # 去重并转字符串
    hard_str = ','.join(sorted(set(hard_found)))
    soft_str = ','.join(sorted(set(soft_found)))
    ai_str = ','.join(sorted(set(ai_found))) if ai_found else '无'
    
    return hard_str, soft_str, ai_str

# ====================== 3. 随机抽取100条 ======================
# 如果总记录少于100，则全部抽取
n_total = len(df)
sample_n = min(100, n_total)
if sample_n < 100:
    print(f"数据总数只有 {n_total} 条，将全部抽取。")
sample_df = df.sample(n=sample_n, random_state=42)

# ====================== 4. 逐行处理，构建结果DataFrame ======================

results = []
for idx, row in sample_df.iterrows():
    # 职位名称
    position = row.get('招聘岗位', '')
    
    # 薪资范围：最低-最高，若为空则填'面议'或其他
    salary_min = row.get('最低月薪', 0)
    salary_max = row.get('最高月薪', 0)
    if pd.isna(salary_min) or pd.isna(salary_max):
        salary_range = '面议'
    else:
        try:
            salary_range = f"{int(salary_min)}-{int(salary_max)}"
        except:
            salary_range = f"{salary_min}-{salary_max}"
    
    # 工作地点（取工作城市，若为空则取'工作区域'或合并）
    location = row.get('工作城市', '')
    if pd.isna(location) or location == '':
        location = row.get('工作区域', '')  # 可选备用
    
    # 职位描述
    desc = row.get('职位描述', '')
    
    # 解析技能
    hard, soft, ai = extract_skills(desc)
    
    # 学历要求
    edu = row.get('学历要求', '')
    if pd.isna(edu):
        edu = '学历不限'
    
    # 经验要求
    exp = row.get('要求经验', '')
    if pd.isna(exp):
        exp = '经验不限'
    
    # 组装记录
    record = {
        '职位名称': position,
        '薪资范围': salary_range,
        '工作地点': location,
        '硬技能': hard,
        '软技能': soft,
        '学历要求': edu,
        '经验要求': exp,
        'AI相关技术栈要求': ai
    }
    results.append(record)

# 转为DataFrame
output_df = pd.DataFrame(results)

# ====================== 5. 输出CSV ======================
output_path = "extracted_100_positions.csv"
output_df.to_csv(output_path, index=False, encoding='utf-8-sig')
print(f"成功提取 {len(output_df)} 条记录，已保存至 {output_path}")

# 可选：预览前几条
print("\n前5条预览：")
print(output_df.head())