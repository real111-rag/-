import pandas as pd
import json
import time
from openai import OpenAI

# ==================== 配置区 ====================
API_KEY = "sk-xxx"
BASE_URL = "https://api.deepseek.com/v1"
MODEL = "deepseek-chat"

# 初始化客户端（新版写法）
client = OpenAI(
    api_key=API_KEY,
    base_url=BASE_URL,
)

INPUT_FILE = "岗位数据新版2024-2026_cleaned.xlsx"
OUTPUT_FILE = "structured_extracted_data.csv"

# 建议先取小批量测试，测试通过后再全量运行
# 取消下面注释即可只处理前 10 条进行测试
# TEST_LIMIT = 10

# ==================== V1 提示词 ====================
V1_PROMPT_TEMPLATE = """
附件内容为企业岗位招聘原始数据，我想从招聘信息中提取字段，包括：职位名称、薪资范围、工作地点、技能要求（硬技能+软技能）、学历要求、经验要求、AI相关技术栈要求，实现结构化提取。

以下是当前这条招聘信息的具体内容：
职位名称：{job_title}
职位描述：{job_desc}
学历要求：{edu}
经验要求：{exp}
其他补充信息：{other}

请严格按以下 JSON 格式输出（不要输出任何其他文字）：
{{
  "职位名称": "",
  "薪资范围": "",
  "工作地点": "",
  "硬技能要求": [],
  "软技能要求": [],
  "学历要求": "",
  "经验要求": "",
  "AI相关技术栈要求": []
}}
"""

# ==================== 读取原始数据 ====================
print("📂 正在读取数据...")
df = pd.read_excel(INPUT_FILE)
print(f"✅ 数据列名：{df.columns.tolist()}\n")

# 字段映射（请根据实际列名调整）
COL_MAP = {
    "job_title": "招聘岗位",
    "job_desc": "职位描述",
    "edu": "学历要求",
    "exp": "要求经验",
    "other": "职位描述"  # 可拼接其他列，如 "职位描述" + "岗位要求"
}

# 可选：合并更多字段作为"其他补充信息"
# df["combined_other"] = df["职位描述"].fillna("") + "\n" + df["岗位要求"].fillna("")
# COL_MAP["other"] = "combined_other"

# ==================== 抽取函数 ====================
def extract_fields(row):
    job_title = row.get(COL_MAP["job_title"], "")
    job_desc = row.get(COL_MAP["job_desc"], "")
    edu = row.get(COL_MAP["edu"], "")
    exp = row.get(COL_MAP["exp"], "")
    other = row.get(COL_MAP["other"], "")

    prompt = V1_PROMPT_TEMPLATE.format(
        job_title=job_title,
        job_desc=job_desc,
        edu=edu,
        exp=exp,
        other=other
    )

    try:
        # 新版调用方式
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "user", "content": prompt}
            ],
            temperature=0
        )
        result_text = response.choices[0].message.content.strip()

        # 去掉 markdown 代码块标记
        if result_text.startswith("```json"):
            result_text = result_text[7:]
        if result_text.startswith("```"):
            result_text = result_text[3:]
        if result_text.endswith("```"):
            result_text = result_text[:-3]
        result_text = result_text.strip()

        return json.loads(result_text)
    except Exception as e:
        print(f"❌ 处理失败，行号 {row.name}: {e}")
        return None

# ==================== 批量处理 ====================
total = len(df)

# 如果设置了 TEST_LIMIT，则只处理前 N 条
if 'TEST_LIMIT' in dir():
    df = df.head(TEST_LIMIT)
    total = len(df)
    print(f"🧪 测试模式：仅处理前 {total} 条\n")

results = []
for idx, row in df.iterrows():
    print(f"⏳ 处理第 {idx+1}/{total} 条...")
    extracted = extract_fields(row)
    if extracted:
        results.append(extracted)
    else:
        results.append({
            "职位名称": "",
            "薪资范围": "",
            "工作地点": "",
            "硬技能要求": [],
            "软技能要求": [],
            "学历要求": "",
            "经验要求": "",
            "AI相关技术栈要求": []
        })
    time.sleep(0.1)  # DeepSeek 速率限制宽松，0.1s 足够

# ==================== 保存结果 ====================
result_df = pd.DataFrame(results)
result_df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")
print(f"\n✅ 抽取完成！共 {len(results)} 条，结果已保存至：{OUTPUT_FILE}")