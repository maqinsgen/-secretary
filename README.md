## 项目说明（CSV 版）

本项目用于对校园新闻进行多维度评分与个性化推荐，已完全移除数据库依赖，基于 CSV 文件即可运行：

- 输入源：`news.csv`
- 分析输出：`analyzed_news.csv`
- 可选个性化输入：`student_needs.csv`
- 个性化输出（示例联动）：`personalized_news_output.json`

### 目录结构

- `analyse.py`：从 `news.csv` 读取数据，调用本地大模型接口进行多维度评分与摘要提取，输出 `analyzed_news.csv`
- `category_utils.py`：分类与打分工具（与原 JS 逻辑等价）
- `personalized_news.py`：基于 CSV 的通用/个性化新闻合成与排序（不依赖数据库）
- `requirements.txt`：Python 依赖

### 依赖环境

- Python 3.10+
- 本地大模型服务（可选）：默认调用 `http://127.0.0.1:11434/api/generate`，模型名 `qwen2.5:latest`
  - 没有模型服务时，`analyse.py` 会自动加入一条测试数据，流程可跑通

安装依赖：

```bash
pip install -r requirements.txt
```

### 准备输入 CSV

1) `news.csv`（最少包含如下列）：

- `title`：标题
- `content`：正文
- `scraped_date`：发布日期（YYYY-MM-DD）
- `url`：链接

示例（CSV 表头）：

```
title,content,scraped_date,url
某通知标题,正文文本...,2025-03-20,https://example.com/a
```

2) 可选：`student_needs.csv`（个性化推荐所需）：

- `studentid`：学号（字符串）
- `study_abroad_need, competition_need, academic_need, career_need, resource_need`：0-10
- `urgency, info_need, participation_willingness, overall_need`：0-10
- `student_text`：自由文本偏好（用于关键词与同义词模糊检索）

示例（CSV 表头）：

```
studentid,study_abroad_need,competition_need,academic_need,career_need,resource_need,urgency,info_need,participation_willingness,overall_need,student_text
20240001,8,6,5,7,4,5,6,7,8,我想关注海外交流与奖学金信息
```

### 运行步骤

1) 执行分析（产生 `analyzed_news.csv`）：

```bash
python analyse.py
```

注意：若无可用大模型接口，脚本会写入一条测试数据，保证后续流程可继续。

2) 生成通用新闻或个性化新闻（通过 `analyse.py` 的联动开关）：

- 通用新闻（前 50 条，按整体相关度排序）：

```powershell
$env:FETCH_NEWS="1"; python analyse.py
```

- 个性化新闻（需要 `student_needs.csv` 与环境变量 `STUDENT_ID`）：

```powershell
$env:FETCH_NEWS="1"; $env:STUDENT_ID="20240001"; python analyse.py
```

结果将导出到 `personalized_news_output.json`。

### 直接以 Python API 使用

```python
from personalized_news import get_news_from_csv, get_personalized_news_from_csv

all_news = get_news_from_csv()  # 通用新闻（默认从 analyzed_news.csv 读取）
p_news = get_personalized_news_from_csv("20240001")  # 个性化新闻
```

### 算法说明（要点）

- `analyse.py` 调用大模型对每条新闻在 8 个维度打分，计算 `overall_relevance` 并生成 `summary`，保存到 `analyzed_news.csv`
- `personalized_news.py`：
  - 对每条新闻计算各类公式分与阈值命中（留学/竞赛/学术/就业/资源）
  - 基于用户需求，应用严格到逐步放宽的过滤策略
  - 综合“新鲜度/个性化分/质量分”进行排序，并做类别多样化抽取
  - 若提供 `student_text`，还会基于关键词/同义词对标题/摘要/正文进行模糊检索，并与模型推荐结果合并

### 常见问题

- 没有大模型服务也能跑吗？可以。会生成一条测试数据，方便验证后续流程。
- 个性化需要什么最少字段？至少提供 `studentid`、`overall_need`、各类需求分（如 `study_abroad_need` 等），以及可选的 `student_text` 用于文本检索增强。
- `id` 如何生成？CSV 版以 `url` 的 MD5 生成稳定 `id`，用于结果去重。


