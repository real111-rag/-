import pandas as pd
import numpy as np
from collections import Counter
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import warnings
warnings.filterwarnings('ignore')

# ------------------------------
# 读取数据
# ------------------------------
try:
    product_df = pd.read_excel('产品.xlsx', sheet_name='Sheet1')
    job_df = pd.read_excel('岗位数据新版2024-2026_cleaned.xlsx', sheet_name='Sheet1')
except FileNotFoundError:
    print("文件未找到，请确保文件在当前目录。")
    exit()

print("数据加载成功。")

# ------------------------------
# 匹配公司
# ------------------------------
product_companies = product_df['公司名称'].unique()
job_df_filtered = job_df[job_df['股票简称'].isin(product_companies)].copy()
print(f"匹配到岗位记录数：{len(job_df_filtered)}")

if len(job_df_filtered) == 0:
    print("未匹配到岗位，请检查公司名称。")
    exit()

# ------------------------------
# 技能提取（与之前相同）
# ------------------------------
skill_keywords = {
    'Java': ['java', 'j2ee', 'spring', 'mybatis', 'hibernate', 'maven', 'gradle'],
    'Python': ['python', 'pandas', 'numpy', 'django', 'flask', 'tornado'],
    'C++': ['c++', 'cpp', 'gcc', 'gdb'],
    '前端': ['html', 'css', 'javascript', 'vue', 'react', 'angular', 'jquery', 'webpack'],
    '数据库': ['sql', 'mysql', 'oracle', 'db2', 'postgresql', 'redis', 'mongodb', 'hive'],
    'Linux': ['linux', 'unix', 'shell', 'bash', '脚本'],
    '云计算/容器': ['docker', 'kubernetes', 'k8s', 'openshift', 'cloud', 'aws', 'azure'],
    'AI/机器学习': ['ai', '人工智能', '机器学习', '深度学习', 'nlp', '自然语言', 'tensorflow', 'pytorch', 'caffe', '大模型', 'llm'],
    '大数据': ['hadoop', 'spark', 'flink', 'kafka', 'storm', 'hbase', 'hdfs', '数据仓库', 'etl'],
    '测试': ['测试', 'test', 'qa', '自动化测试', '性能测试', 'jmeter', 'selenium'],
    '运维': ['运维', 'devops', '监控', 'zabbix', 'prometheus', 'ansible', 'puppet'],
    '网络': ['网络', 'tcp/ip', '路由', '交换', '防火墙', 'ccnp', 'ccie'],
    '安全': ['安全', '渗透', '漏洞', '加密', '密码学', '身份认证', '零信任'],
    '嵌入式': ['嵌入式', 'arm', 'mcu', 'rtos', 'linux驱动', '硬件'],
    '项目管理': ['项目管理', 'pmp', '敏捷', 'scrum', '需求分析', '产品经理'],
    '金融业务': ['金融', '银行', '信贷', '风控', '保险', '证券', '理财', '支付', '清算'],
    '销售/市场': ['销售', '市场', '商务', '客户经理', 'bd', '渠道'],
}

skill_map = {}
for cat, words in skill_keywords.items():
    for w in words:
        skill_map[w.lower()] = cat

def extract_skills(text):
    if pd.isna(text):
        return []
    text = str(text).lower()
    found = set()
    for word, cat in skill_map.items():
        if word in text:
            found.add(cat)
    return list(found)

job_df_filtered['skills'] = job_df_filtered['职位描述'].apply(extract_skills)

# 统计每家公司技能频次
company_skills = {}
for _, row in job_df_filtered.iterrows():
    comp = row['股票简称']
    skills = row['skills']
    if comp not in company_skills:
        company_skills[comp] = Counter()
    company_skills[comp].update(skills)

company_job_count = job_df_filtered.groupby('股票简称').size().to_dict()
product_df['job_count'] = product_df['公司名称'].map(company_job_count).fillna(0).astype(int)

has_job = product_df[product_df['job_count'] > 0].sort_values('job_count', ascending=False)

# ------------------------------
# 可视化（使用 plotly）
# ------------------------------

# 1. 各公司岗位数量（柱状图，按核心方向着色）
fig1 = px.bar(has_job, x='公司名称', y='job_count', color='核心方向',
              title='各公司招聘岗位数量（按核心方向着色）',
              labels={'公司名称': '公司', 'job_count': '岗位数量'})
fig1.update_layout(xaxis_tickangle=-90)
fig1.show()
fig1.write_html('公司岗位数量.html')  # 保存为HTML，可交互

# 2. 核心方向技能需求（Top5核心方向，每个展示Top10技能）
# 计算每个核心方向的技能总和
core_skills = {}
for _, row in has_job.iterrows():
    core = row['核心方向']
    comp = row['公司名称']
    if comp in company_skills:
        if core not in core_skills:
            core_skills[core] = Counter()
        core_skills[core].update(company_skills[comp])

top_cores = has_job.groupby('核心方向').size().sort_values(ascending=False).head(5).index.tolist()

# 为每个核心方向创建子图
fig2 = make_subplots(rows=1, cols=len(top_cores), subplot_titles=top_cores, shared_yaxes=True)
for i, core in enumerate(top_cores, start=1):
    skills, counts = zip(*core_skills[core].most_common(10))
    fig2.add_trace(go.Bar(y=skills, x=counts, orientation='h', name=core), row=1, col=i)
fig2.update_layout(title_text='不同核心方向的Top10技能需求', height=600, width=1200)
fig2.show()
fig2.write_html('核心方向技能需求.html')

# 3. 热力图（前10公司 vs 前10技能）
top_companies = has_job.head(10)['公司名称'].tolist()
all_skill_counts = Counter()
for c in company_skills.values():
    all_skill_counts.update(c)
top_skills_list = [s for s, _ in all_skill_counts.most_common(10)]

heatmap_data = []
for comp in top_companies:
    row = [company_skills.get(comp, Counter()).get(skill, 0) for skill in top_skills_list]
    heatmap_data.append(row)

heatmap_df = pd.DataFrame(heatmap_data, index=top_companies, columns=top_skills_list)
fig3 = px.imshow(heatmap_df, text_auto=True, aspect="auto",
                 title='头部公司 vs 主要技能需求热力图',
                 labels=dict(x="技能", y="公司", color="频次"))
fig3.show()
fig3.write_html('热力图.html')

# 4. 薪资箱线图（按核心方向）
job_df_filtered['min_salary'] = pd.to_numeric(job_df_filtered['最低月薪'], errors='coerce')
job_df_filtered['max_salary'] = pd.to_numeric(job_df_filtered['最高月薪'], errors='coerce')
job_df_filtered['avg_salary'] = (job_df_filtered['min_salary'] + job_df_filtered['max_salary']) / 2
job_df_filtered['核心方向'] = job_df_filtered['股票简称'].map(product_df.set_index('公司名称')['核心方向'])
salary_df = job_df_filtered[['核心方向', 'avg_salary']].dropna()
salary_df = salary_df[salary_df['核心方向'].isin(top_cores)]

fig4 = px.box(salary_df, x='核心方向', y='avg_salary', title='主要核心方向的平均月薪分布',
              labels={'核心方向': '核心方向', 'avg_salary': '平均月薪 (元)'})
fig4.show()
fig4.write_html('薪资分布.html')

print("✅ 所有图表已生成，请查看 HTML 文件。")