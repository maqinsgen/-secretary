import pandas as pd
import re
import requests
import os
import json

# 添加调试信息
print("当前工作目录:", os.getcwd())
if os.path.exists('news.csv'):
    print("news.csv 文件存在")
    print("文件大小:", os.path.getsize('news.csv'), "字节")
else:
    print("news.csv 文件不存在")

try:
    # 读取CSV文件，确保使用UTF-8编码
    df = pd.read_csv('news.csv', encoding='utf-8')
    
    # 添加数据检查
    print("CSV文件读取成功")
    print("数据条数:", len(df))
    print("列名:", df.columns.tolist())
    if not df.empty:
        print("第一条数据:")
        print(df.iloc[0])
    else:
        print("CSV文件为空")
        
except Exception as e:
    print("读取CSV文件时出错:", str(e))

# 定义关键词列表 - 仅用于初步筛选
study_abroad_keywords = ['留学', '国际合作', '海外', '国外', '交换生', '国际交流', '出国', '萨里大学', '国际化']
competition_keywords = ['比赛', '大赛', '竞赛', '教学创新大赛', '名师奖', '征集', '奖励']

# 创建筛选函数
def has_keywords(text, keywords):
    if isinstance(text, str):
        for keyword in keywords:
            if keyword in text:
                return True
    return False

# 注释掉筛选代码
# study_abroad_news = df[df['title'].apply(lambda x: has_keywords(x, study_abroad_keywords)) | 
#                    df['content'].apply(lambda x: has_keywords(x, study_abroad_keywords))]

# competition_news = df[df['title'].apply(lambda x: has_keywords(x, competition_keywords)) | 
#                   df['content'].apply(lambda x: has_keywords(x, competition_keywords))]

# filtered_news = pd.concat([study_abroad_news, competition_news]).drop_duplicates()

# 直接使用全部数据
filtered_news = df

# 按日期排序
filtered_news = filtered_news.sort_values(by='scraped_date', ascending=False)

# 使用大模型深度分析每条消息的多维度相关性和价值
def analyze_news_with_llm(news_df):
    url = "http://127.0.0.1:11434/api/generate"
    analyzed_results = []
    
    print("正在使用大模型分析消息的多维度相关性...")
    
    for index, row in news_df.iterrows():
        title = row['title']
        content = row['content']
        
        prompt = f"""
        请分析以下校园通知在8个不同维度的相关性和价值，为每个维度打分（1-9分，9分为最高）：
        
        标题: {title}
        
        内容: {content}
        
        请对以下8个维度进行评分，请严格按照以下格式输出（每行一个评分，冒号后面直接写分数）：
        留学相关度: 整数
        竞赛相关度: 整数
        学术价值: 整数
        就业价值: 整数
        时效性: 整数
        受众广泛性: 整数
        资源获取: 整数
        参与难度: 整数
        
        请同时提供一个20字以内的重点摘要。
        
        重点摘要: [在这里写摘要内容]
        
        同时，请从内容中提取所有截止日期或重要时间节点，按照以下格式输出：
        
        重要日期：
        事项1: YYYY-MM-DD
        事项2: YYYY-MM-DD
        ...
        
        如果没有任何截止日期或重要时间节点，请输出"重要日期：无"。
        重要日期必须是合法的日期格式，如2025-01-01，不能是2025-01-01至2025-01-02,而且只能是这个格式
        """
        
        payload = {
            "model": "qwen2.5:latest",
            "prompt": prompt,
            "stream": False
        }
        
        try:
            response = requests.post(url, json=payload, timeout=30)
            
            if response.status_code == 200:
                result = response.json()
                analysis = result.get("response", "").strip()

                
                print(analysis)
                # 提取各维度评分
                scores = {}
                dimensions = [
                    "留学相关度", "竞赛相关度", "学术价值", "就业价值", 
                    "时效性", "受众广泛性", "资源获取", "参与难度"
                ]
                
                for dimension in dimensions:
                    score = 1  # 默认最低分
                    # 修改正则表达式，使其更宽松地匹配不同格式
                    pattern = f"{dimension}[：:].*(\\d+)"
                    match = re.search(pattern, analysis)
                    if match:
                        try:
                            score = int(match.group(1))
                            # 确保分数在1-10之间
                            score = max(1, min(score, 10))
                            print(f"成功匹配 {dimension}: {score}")
                        except:
                            print(f"无法转换 {dimension} 的分数")
                            pass
                    else:
                        print(f"未匹配到 {dimension} 的分数")
                    scores[dimension] = score
                
                # 调试输出所有分数
                print("提取的所有分数:", scores)
                
                # 计算综合相关度（可以根据需要调整权重）并降低阈值
                overall_relevance = (scores["留学相关度"] + scores["竞赛相关度"]) / 2
                print(f"计算的综合相关度: {overall_relevance}")
                
                # 提取重要日期
                deadlines = []
                deadline_pattern = r"重要日期：\s*(.*?)(?:\n\n|\Z)"
                deadline_match = re.search(deadline_pattern, analysis, re.DOTALL)
                
                if deadline_match and "重要日期：无" not in deadline_match.group(1):
                    deadline_text = deadline_match.group(1).strip()
                    for line in deadline_text.split('\n'):
                        if ':' in line:
                            event, date = line.split(':', 1)
                            event = event.strip()
                            date = date.strip()
                            if re.match(r'\d{4}-\d{2}-\d{2}', date):  # 确保日期格式正确
                                deadlines.append({'event': event, 'date': date})
                
                # 降低阈值，接受更多新闻
                if overall_relevance >= 1:  # 把阈值从3降到1
                    # 提取摘要
                    summary = ""
                    summary_pattern = r"重点摘要:\s*(.*?)(?:\n|$)"
                    summary_match = re.search(summary_pattern, analysis, re.DOTALL)
                    if summary_match:
                        summary = summary_match.group(1).strip()
                    
                    # 仅保留相关度较高的消息
                    analyzed_results.append({
                        'title': title,
                        'content': content,
                        'scraped_date': row['scraped_date'],
                        'url': row['url'],
                        'analysis': analysis,
                        'summary': summary,
                        'study_abroad_score': scores["留学相关度"],
                        'competition_score': scores["竞赛相关度"],
                        'academic_value': scores["学术价值"],
                        'career_value': scores["就业价值"],
                        'timeliness': scores["时效性"],
                        'audience_breadth': scores["受众广泛性"],
                        'resource_value': scores["资源获取"],
                        'participation_ease': scores["参与难度"],
                        'overall_relevance': overall_relevance,
                        'deadlines': deadlines
                    })
                
                print(f"已分析: {title} - 留学相关度: {scores['留学相关度']}, 竞赛相关度: {scores['竞赛相关度']}")
            else:
                print(f"分析失败: {title} - 状态码: {response.status_code}")
        except Exception as e:
            print(f"分析出错: {title} - 错误: {str(e)}")
    
    return pd.DataFrame(analyzed_results)

# 使用大模型分析
analyzed_news = analyze_news_with_llm(filtered_news)

# 检查DataFrame是否为空或是否包含必要的列
if analyzed_news.empty:
    print("警告: 分析结果为空，没有找到相关信息")
    # 创建一个空的DataFrame，但包含所有必要的列，以便后续代码可以正常运行
    analyzed_news = pd.DataFrame(columns=[
        'title', 'content', 'scraped_date', 'url', 'analysis', 'summary',
        'study_abroad_score', 'competition_score', 'academic_value',
        'career_value', 'timeliness', 'audience_breadth',
        'resource_value', 'participation_ease', 'overall_relevance'
    ])
    # 如果分析结果为空，添加一条测试数据
    print("添加一条测试数据以验证流程")
    test_data = {
        'title': '测试数据 - 留学信息',
        'content': '这是一条测试内容，用于验证数据处理流程',
        'scraped_date': '2025-03-20',
        'url': 'http://test.example.com',
        'analysis': '测试分析结果',
        'summary': '测试摘要内容',
        'study_abroad_score': 8,
        'competition_score': 5,
        'academic_value': 7,
        'career_value': 6,
        'timeliness': 9,
        'audience_breadth': 7,
        'resource_value': 8,
        'participation_ease': 6,
        'overall_relevance': 6.5
    }
    analyzed_news = pd.DataFrame([test_data])
else:
    # 确保所有必要的列都存在
    required_columns = ['overall_relevance', 'timeliness', 'scraped_date']
    missing_columns = [col for col in required_columns if col not in analyzed_news.columns]
    
    if missing_columns:
        print(f"警告: 缺少以下列: {missing_columns}")
        # 添加缺失的列，填充默认值
        for col in missing_columns:
            if col == 'overall_relevance':
                analyzed_news[col] = 1.0  # 默认相关度
            elif col == 'timeliness':
                analyzed_news[col] = 1    # 默认时效性
            # scraped_date应该已经存在，如果不存在则有更大的问题

# 现在安全地进行排序
if not analyzed_news.empty and all(col in analyzed_news.columns for col in ['overall_relevance', 'timeliness', 'scraped_date']):
    analyzed_news = analyzed_news.sort_values(
        by=['overall_relevance', 'timeliness', 'scraped_date'], 
        ascending=[False, False, False]
    )

# 打印结果
print("\n大模型多维度分析后的校园信息：")
print(f"共找到 {len(analyzed_news)} 条相关信息\n")

# 打印每条消息的标题和维度评分
for i, row in analyzed_news.iterrows():
    print(f"{row['title']}")
    print(f"发布日期: {row['scraped_date']}")
    print(f"留学相关度: {row['study_abroad_score']}/10 | 竞赛相关度: {row['competition_score']}/10")
    print(f"学术价值: {row['academic_value']}/10 | 就业价值: {row['career_value']}/10")
    print(f"时效性: {row['timeliness']}/10 | 受众广泛性: {row['audience_breadth']}/10")
    print(f"资源价值: {row['resource_value']}/10 | 参与难度(越高越容易): {row['participation_ease']}/10")
    print(f"摘要: {row['summary']}")
    
    # 打印重要日期
    if 'deadlines' in row and row['deadlines']:
        print("重要截止日期:")
        for deadline in row['deadlines']:
            print(f"  - {deadline['event']}: {deadline['date']}")
    
    print("-" * 80)

# 保存分析后的结果到新文件（仅 CSV，不依赖数据库）
analyzed_news.to_csv('analyzed_news.csv', index=False, encoding='utf-8')
print("\n分析结果已保存至 analyzed_news.csv")

# 可选联动：基于数据库中的内容返回新闻（通用/个性化）
try:
    from personalized_news import (
        get_news_from_csv,
        get_personalized_news_from_csv,
    )

    fetch_flag = os.environ.get('FETCH_NEWS', '0')
    if fetch_flag == '1':
        student_id = os.environ.get('STUDENT_ID')
        if student_id:
            print(f"\n开始为学生 {student_id} 获取个性化新闻（CSV）...")
            news = get_personalized_news_from_csv(student_id)
        else:
            print("\n未提供 STUDENT_ID，获取通用新闻（CSV）...")
            news = get_news_from_csv()

        # 导出 JSON 结果，便于前端/后续流程使用
        output_path = 'personalized_news_output.json'
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(news, f, ensure_ascii=False, indent=2)
        print(f"新闻结果已导出到 {output_path}，共 {len(news)} 条")
except Exception as e:
    print(f"联动个性化模块（CSV）时出现问题: {e}")
