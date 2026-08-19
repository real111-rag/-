import pandas as pd
import numpy as np
import re
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from sklearn.preprocessing import MinMaxScaler
import sys

# ------------------------------
# 1. 加载数据（固定）
# ------------------------------
print("正在加载数据...")
product_df = pd.read_excel('产品.xlsx', sheet_name='Sheet1')
job_df = pd.read_excel('岗位数据新版2024-2026_cleaned.xlsx', sheet_name='Sheet1')

def clean_salary(val):
    if pd.isna(val):
        return np.nan
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).strip()
    s = re.sub(r'[^\d.]', '', s)
    if s == '':
        return np.nan
    try:
        return float(s)
    except:
        return np.nan

job_df['最低月薪_clean'] = job_df['最低月薪'].apply(clean_salary)
job_df['最高月薪_clean'] = job_df['最高月薪'].apply(clean_salary)
job_df = job_df.dropna(subset=['最低月薪_clean', '最高月薪_clean', '职位描述'])
job_df['avg_salary'] = (job_df['最低月薪_clean'] + job_df['最高月薪_clean']) / 2

# 只保留在 product_df 中的公司
product_companies = product_df['公司名称'].unique()
job_df = job_df[job_df['股票简称'].isin(product_companies)].copy()
print(f"加载完成，共 {len(job_df)} 个有效岗位。")

# 技能关键词定义
skill_keywords = {
    'Java': ['java','j2ee','spring','mybatis','hibernate','maven','gradle'],
    'Python': ['python','pandas','numpy','django','flask','tornado'],
    'C++': ['c++','cpp','gcc','gdb'],
    '前端': ['html','css','javascript','vue','react','angular','jquery','webpack'],
    '数据库': ['sql','mysql','oracle','db2','postgresql','redis','mongodb','hive'],
    'Linux': ['linux','unix','shell','bash','脚本'],
    '云/容器': ['docker','kubernetes','k8s','openshift','cloud','aws','azure'],
    'AI/ML': ['ai','人工智能','机器学习','深度学习','nlp','自然语言','tensorflow','pytorch','caffe','大模型','llm'],
    '大数据': ['hadoop','spark','flink','kafka','storm','hbase','hdfs','数据仓库','etl'],
    '测试': ['测试','test','qa','自动化测试','性能测试','jmeter','selenium'],
    '运维': ['运维','devops','监控','zabbix','prometheus','ansible','puppet'],
    '网络': ['网络','tcp/ip','路由','交换','防火墙','ccnp','ccie'],
    '安全': ['安全','渗透','漏洞','加密','密码学','身份认证','零信任'],
    '嵌入式': ['嵌入式','arm','mcu','rtos','linux驱动','硬件'],
    '项目管理': ['项目管理','pmp','敏捷','scrum','需求分析','产品经理'],
    '金融业务': ['金融','银行','信贷','风控','保险','证券','理财','支付','清算'],
    '销售/市场': ['销售','市场','商务','客户经理','bd','渠道'],
}
skill_columns = list(skill_keywords.keys())

def extract_skill_vector(text):
    if pd.isna(text):
        return [0]*len(skill_columns)
    text = str(text).lower()
    vector = []
    for cat, words in skill_keywords.items():
        if any(w in text for w in words):
            vector.append(1)
        else:
            vector.append(0)
    return vector

job_df['skill_vector'] = job_df['职位描述'].apply(extract_skill_vector)

# ------------------------------
# 2. 交互式用户输入
# ------------------------------
print("\n===== 请填写您的求职偏好 =====")

# 2.1 技能权重（输入0~1之间的数值，可带小数）
print("\n请为每个技能输入您的需求权重（0~1），直接回车表示使用默认值0.5")
user_skill_weights = {}
for skill in skill_columns:
    val = input(f"{skill} (默认0.5): ").strip()
    if val == '':
        user_skill_weights[skill] = 0.5
    else:
        try:
            w = float(val)
            if w < 0 or w > 1:
                print("输入超出范围，使用默认0.5")
                user_skill_weights[skill] = 0.5
            else:
                user_skill_weights[skill] = w
        except:
            print("输入无效，使用默认0.5")
            user_skill_weights[skill] = 0.5

# 2.2 期望薪资
while True:
    sal_input = input("\n请输入期望月薪（元，如15000）: ").strip()
    try:
        user_expected_salary = float(sal_input)
        break
    except:
        print("请输入有效数字")

# 2.3 公司规模偏好（用该公司招聘岗位数量作为规模指标）
print("\n公司规模偏好：数值越大代表公司越大。输入您偏好的公司招聘岗位数量（如30表示中等规模）")
while True:
    size_input = input("请输入偏好值（默认30）: ").strip()
    if size_input == '':
        user_preferred_size = 30
        break
    try:
        user_preferred_size = float(size_input)
        break
    except:
        print("请输入有效数字")

print("\n===== 您的画像已设置 =====")
print("技能权重:", {k:round(v,2) for k,v in user_skill_weights.items() if v>0})
print(f"期望薪资: {user_expected_salary} 元")
print(f"偏好公司规模: {user_preferred_size}")

# ------------------------------
# 3. 计算匹配度
# ------------------------------
# 3.1 技能匹配（余弦相似度）
user_skill_list = [user_skill_weights[col] for col in skill_columns]
def cosine_sim(a, b):
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-8)

skill_scores = []
for vec in job_df['skill_vector']:
    sim = cosine_sim(vec, user_skill_list)
    skill_scores.append(sim)
job_df['skill_match'] = skill_scores

# 3.2 薪资匹配
salary_diff = np.abs(job_df['avg_salary'] - user_expected_salary)
job_df['salary_match'] = np.exp(-salary_diff / 5000)   # 容忍度5000

# 3.3 公司规模匹配（正态分布）
company_size = job_df.groupby('股票简称')['招聘岗位'].count().to_dict()
job_df['company_size'] = job_df['股票简称'].map(company_size)
job_df['size_match'] = np.exp(-((job_df['company_size'] - user_preferred_size)**2) / (2 * 15**2))

# 综合得分
weight_skill = 0.6
weight_salary = 0.3
weight_size = 0.1
job_df['total_score'] = (weight_skill * job_df['skill_match'] +
                         weight_salary * job_df['salary_match'] +
                         weight_size * job_df['size_match'])

# ------------------------------
# 4. 生成Top20推荐并添加点评
# ------------------------------
top_n = 20
recommend_df = job_df.sort_values('total_score', ascending=False).head(top_n).copy()

def generate_comment(row):
    comment = f"技能匹配度 {row['skill_match']:.2f}（"
    user_high = [col for col in skill_columns if user_skill_weights[col] >= 0.7]
    job_has = [col for col, v in zip(skill_columns, row['skill_vector']) if v == 1]
    matched = [s for s in user_high if s in job_has]
    if matched:
        comment += "匹配关键技能：" + "、".join(matched[:3])
    else:
        comment += "技能匹配较弱"
    comment += f"）；薪资匹配度 {row['salary_match']:.2f}（期望{user_expected_salary}元，岗位{int(row['avg_salary'])}元）；"
    comment += f"公司规模匹配度 {row['size_match']:.2f}（该公司有{int(row['company_size'])}个岗位）。"
    return comment

recommend_df['点评'] = recommend_df.apply(generate_comment, axis=1)

# 输出到控制台
print("\n" + "="*80)
print(f"===== 个性化岗位推荐 Top {top_n}（含点评）=====")
print("="*80)
display_cols = ['股票简称', '招聘岗位', 'avg_salary', 'total_score', '点评']
for idx, row in recommend_df[display_cols].iterrows():
    print(f"\n【{row['招聘岗位']}】 @ {row['股票简称']}")
    print(f"  月薪: {int(row['avg_salary'])} 元")
    print(f"  综合得分: {row['total_score']:.4f}")
    print(f"  点评: {row['点评']}")

# 保存CSV
recommend_df[display_cols].to_csv('交互推荐结果_含点评.csv', index=False, encoding='utf-8-sig')
print(f"\n结果已保存至 交互推荐结果_含点评.csv")

# ------------------------------
# 5. 可视化（plotly 生成HTML）
# ------------------------------
print("\n正在生成可视化图表...")

# 图1：综合得分条形图
fig1 = go.Figure()
fig1.add_trace(go.Bar(
    x=recommend_df['招聘岗位'] + ' (' + recommend_df['股票简称'] + ')',
    y=recommend_df['total_score'],
    text=recommend_df['total_score'].round(3),
    textposition='outside',
    marker_color='lightseagreen'
))
fig1.update_layout(title=f'推荐岗位综合得分排名（用户期望薪资{user_expected_salary}元）',
                   xaxis_title='岗位', yaxis_title='综合得分',
                   xaxis_tickangle=-45, height=500)
fig1.write_html('交互推荐_综合得分.html')
fig1.show()

# 图2：各维度得分分解（分组条形图）
fig2 = go.Figure()
fig2.add_trace(go.Bar(name='技能匹配', x=recommend_df['招聘岗位'], y=recommend_df['skill_match'], marker_color='royalblue'))
fig2.add_trace(go.Bar(name='薪资匹配', x=recommend_df['招聘岗位'], y=recommend_df['salary_match'], marker_color='coral'))
fig2.add_trace(go.Bar(name='规模匹配', x=recommend_df['招聘岗位'], y=recommend_df['size_match'], marker_color='mediumseagreen'))
fig2.update_layout(barmode='group', title='各维度匹配得分分解',
                   xaxis_title='岗位', yaxis_title='匹配度', xaxis_tickangle=-45, height=500)
fig2.write_html('交互推荐_维度分解.html')
fig2.show()

print("\n可视化图表已生成：")
print("  - 交互推荐_综合得分.html")
print("  - 交互推荐_维度分解.html")
print("请用浏览器打开查看。")