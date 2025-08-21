"""
Python 版个性化新闻服务（CSV 版）：
- 提供通用新闻查询 `get_news_from_csv`
- 提供个性化新闻查询 `get_personalized_news_from_csv`

完全移除数据库依赖，仅依赖 `analyzed_news.csv` 与可选的 `student_needs.csv`。
"""

from typing import Any, Dict, List, Tuple
from datetime import datetime
import hashlib
import pandas as pd

from category_utils import calculate_category_formulas, get_category_label


def _format_date(date_value: Any) -> Any:
    if not date_value:
        return None
    if isinstance(date_value, (datetime,)):
        return date_value.date().isoformat()
    try:
        dt = datetime.fromisoformat(str(date_value))
        return dt.date().isoformat()
    except Exception:
        try:
            # 常见格式兜底
            dt = datetime.strptime(str(date_value), "%Y-%m-%d")
            return dt.date().isoformat()
        except Exception:
            return str(date_value)

def _load_news_csv(path: str = "analyzed_news.csv") -> List[Dict[str, Any]]:
    try:
        df = pd.read_csv(path, encoding="utf-8")
    except Exception:
        return []
    records: List[Dict[str, Any]] = []
    for _, row in df.iterrows():
        item = {k: row.get(k) for k in df.columns}
        # 生成稳定 id（基于 url）
        url = str(item.get("url", ""))
        md5v = hashlib.md5(url.encode("utf-8")).hexdigest() if url else hashlib.md5(str(_).encode("utf-8")).hexdigest()
        item["id"] = int(md5v[:8], 16)
        # 标准化日期
        item["scraped_date"] = _format_date(item.get("scraped_date"))
        # 缺省字段兜底
        for f in [
            "study_abroad_score","competition_score","academic_value","career_value",
            "timeliness","audience_breadth","resource_value","participation_ease","overall_relevance"
        ]:
            if f not in item or pd.isna(item[f]):
                item[f] = 0
        # 文本字段兜底
        item["title"] = str(item.get("title") or "")
        item["summary"] = str(item.get("summary") or "")
        item["content"] = str(item.get("content") or "")
        records.append(item)
    return records


def get_news_from_csv(limit: int = 50, news_csv_path: str = "analyzed_news.csv") -> List[Dict[str, Any]]:
    rows = _load_news_csv(news_csv_path)
    rows.sort(key=lambda x: float(x.get("overall_relevance", 0) or 0), reverse=True)
    return rows[:limit]


def _extract_keywords_with_synonyms(text: str) -> Tuple[List[str], List[Dict[str, Any]]]:
    import re

    clean_text = re.sub(r"[.,，。！？；：\"\"''《》【】()（）\[\]]", " ", text or "")

    segmented_words: List[str] = []
    specials = [
        ("出访参会", ["出访", "参会"]),
        ("学生活动", ["学生", "活动"]),
        ("课程设计", ["课程", "设计"]),
        ("毕业实习", ["毕业", "实习"]),
        ("答辩安排", ["答辩", "安排"]),
        ("校企合作", ["校企", "合作"]),
        ("专业考试", ["专业", "考试"]),
        ("推免生", ["推免", "研究生"]),
        ("科研比赛", ["科研", "比赛"]),
    ]

    processed = clean_text
    for phrase, segs in specials:
        if phrase in processed:
            segmented_words.extend(segs)
            processed = processed.replace(phrase, " ")

    space_split_words = [w for w in processed.split() if len(w) > 1]
    long_words = [w for w in space_split_words if len(w) >= 4]
    bigrams: List[str] = []
    for w in long_words:
        for i in range(0, len(w) - 1, 2):
            bg = w[i : i + 2]
            if len(bg) == 2:
                bigrams.append(bg)

    words = list({*segmented_words, *space_split_words, *bigrams})
    stopwords = set(
        [
            "的",
            "了",
            "是",
            "在",
            "我",
            "有",
            "和",
            "就",
            "不",
            "人",
            "都",
            "一",
            "一个",
            "上",
            "也",
            "很",
            "到",
            "说",
            "要",
            "去",
            "你",
            "会",
            "着",
            "没有",
            "看",
            "好",
            "自己",
            "这",
        ]
    )
    filtered = [w for w in words if w not in stopwords and len(w) > 1]

    synonym_map = {
        "比赛": ["竞赛", "竞技", "大赛", "赛事", "挑战赛"],
        "竞赛": ["比赛", "竞技", "大赛", "赛事", "挑战赛"],
        "奖学金": ["助学金", "奖励金", "奖金"],
        "出国": ["留学", "出访", "海外交流", "国际交流"],
        "留学": ["出国", "海外学习", "国际交换", "交换生"],
        "就业": ["工作", "职业", "就职", "求职", "实习"],
        "实习": ["实践", "工作", "就业", "实训"],
        "考研": ["研究生", "推免", "保研", "考核"],
        "研究生": ["考研", "推免", "保研", "硕士"],
        "讲座": ["报告", "演讲", "分享会", "宣讲会"],
        "报告": ["讲座", "分享会", "宣讲会"],
        "科研": ["研究", "学术", "论文"],
        "学术": ["科研", "研究", "论文", "学习"],
        "推免": ["保研", "考研", "研究生"],
        "保研": ["推免", "考研", "研究生"],
        "参会": ["会议", "大会", "座谈会", "研讨会"],
        "会议": ["参会", "座谈会", "研讨会"],
        "出访": ["访问", "出行", "交流"],
        "交流": ["沟通", "互动", "分享"],
        "活动": ["项目", "计划", "行动", "方案"],
        "项目": ["活动", "计划", "方案"],
    }

    synonym_sets: List[Dict[str, Any]] = []
    for kw in filtered:
        if kw in synonym_map:
            synonym_sets.append({"original": kw, "synonyms": synonym_map[kw]})

    keywords = filtered[:10]
    return keywords, synonym_sets


def _create_search_results_from_list(news_list: List[Dict[str, Any]], search_keyword: str, original_keyword: str) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for item in news_list:
        title = item.get("title") or ""
        summary = item.get("summary") or ""
        content = item.get("content") or ""
        relevance = 0
        if search_keyword in title:
            relevance += 3
        if search_keyword in summary:
            relevance += 2
        if search_keyword in content:
            relevance += 1
        if relevance == 0:
            continue
        enriched = dict(item)
        enriched["matched_keyword"] = original_keyword
        enriched["search_keyword"] = search_keyword
        enriched["relevance_score"] = relevance
        out.append(enriched)
    # 排序与裁剪在外层进行
    return out


def _apply_custom_filters(news_list: List[Dict[str, Any]], user_needs: Dict[str, Any]) -> List[Dict[str, Any]]:
    urgency = float(user_needs.get("urgency", 0) or 0)
    overall_need = float(user_needs.get("overall_need", 0) or 0)

    min_categories_required = 1 if urgency >= 4 else 0
    if urgency >= 6:
        min_categories_required = 1

    min_quality_score = 5.5
    if overall_need > 7:
        min_quality_score = 7.5
    elif overall_need > 5:
        min_quality_score = 6.5

    needs_array = [
        {"type": "study_abroad", "score": float(user_needs.get("study_abroad_need", 0) or 0)},
        {"type": "competition", "score": float(user_needs.get("competition_need", 0) or 0)},
        {"type": "academic", "score": float(user_needs.get("academic_need", 0) or 0)},
        {"type": "career", "score": float(user_needs.get("career_need", 0) or 0)},
        {"type": "resource", "score": float(user_needs.get("resource_need", 0) or 0)},
    ]
    top_needs = sorted(needs_array, key=lambda x: x["score"], reverse=True)[:3]
    top_needs = [n for n in top_needs if n["score"] > 5]

    def passes_strict(n: Dict[str, Any]) -> bool:
        if float(n.get("qualityScore", 0)) < min_quality_score:
            return False
        for need in top_needs:
            if need["type"] == "study_abroad" and n.get("meetsStudyAbroadThreshold"):
                return True
            if need["type"] == "competition" and n.get("meetsCompetitionThreshold"):
                return True
            if need["type"] == "academic" and n.get("meetsAcademicThreshold"):
                return True
            if need["type"] == "career" and n.get("meetsCareerThreshold"):
                return True
            if need["type"] == "resource" and n.get("meetsResourceThreshold"):
                return True

        if int(n.get("matchedCategories", 0)) >= min_categories_required and float(n.get("personalizedScore", 0)) > 5:
            return True
        if float(n.get("personalizedScore", 0)) > 7:
            return True
        if float(n.get("overall_relevance", 1)) < 0.5:
            return False

        for need in top_needs:
            if need["type"] == "study_abroad" and float(n.get("study_abroad_score", 0)) > 8:
                return True
            if need["type"] == "competition" and float(n.get("competition_score", 0)) > 8:
                return True
            if need["type"] == "academic" and float(n.get("academic_value", 0)) > 8:
                return True
            if need["type"] == "career" and float(n.get("career_value", 0)) > 8:
                return True
            if need["type"] == "resource" and float(n.get("resource_value", 0)) > 8:
                return True

        return False

    filtered = [n for n in news_list if passes_strict(n)]

    dynamic_cap = 25
    if overall_need >= 8:
        dynamic_cap = 50
    elif overall_need >= 5:
        dynamic_cap = 35

    if len(filtered) >= dynamic_cap:
        return _sort_and_limit(filtered, dynamic_cap)

    # 适度放宽
    relaxed = []
    for n in news_list:
        if float(n.get("qualityScore", 0)) >= (min_quality_score - 1) and float(n.get("personalizedScore", 0)) > 4:
            relaxed.append(n)
            continue

        for need in top_needs:
            field = (
                "study_abroad_score"
                if need["type"] == "study_abroad"
                else "competition_score"
                if need["type"] == "competition"
                else "academic_value"
                if need["type"] == "academic"
                else "career_value"
                if need["type"] == "career"
                else "resource_value"
            )
            if float(n.get(field, 0)) > 7:
                relaxed.append(n)
                break

    existed = {n["id"] for n in filtered}
    for n in relaxed:
        if n["id"] not in existed:
            filtered.append(n)

    if len(filtered) >= dynamic_cap:
        return _sort_and_limit(filtered, dynamic_cap)

    # 进一步放宽
    more_relaxed = []
    for n in news_list:
        if float(n.get("qualityScore", 0)) < 4:
            continue
        ok = False
        for need in top_needs:
            if need["type"] == "study_abroad" and float(n.get("study_abroad_score", 0)) > 7:
                ok = True
                break
            if need["type"] == "competition" and float(n.get("competition_score", 0)) > 7:
                ok = True
                break
            if need["type"] == "academic" and float(n.get("academic_value", 0)) > 7:
                ok = True
                break
            if need["type"] == "career" and float(n.get("career_value", 0)) > 7:
                ok = True
                break
            if need["type"] == "resource" and float(n.get("resource_value", 0)) > 7:
                ok = True
                break
        if ok or float(n.get("overall_relevance", 0)) > 0.6:
            more_relaxed.append(n)

    existed = {n["id"] for n in filtered}
    for n in more_relaxed:
        if n["id"] not in existed:
            filtered.append(n)

    return _sort_and_limit(filtered, dynamic_cap)


def _sort_and_limit(news_list: List[Dict[str, Any]], limit: int) -> List[Dict[str, Any]]:
    def recency_score(item: Dict[str, Any]) -> float:
        try:
            date_str = item.get("scraped_date")
            if not date_str:
                return 0.0
            dt = datetime.fromisoformat(str(date_str))
            days = max(0, (datetime.now() - dt).days)
            if days <= 3:
                return 3.0
            if days <= 7:
                return 2.5
            if days <= 30:
                return 2.0
            if days <= 90:
                return 1.0
            return 0.0
        except Exception:
            return 0.0

    enriched = []
    for item in news_list:
        rank = (
            recency_score(item) * 0.35
            + float(item.get("personalizedScore", 0)) * 0.45
            + float(item.get("qualityScore", 0)) * 0.20
        )
        enriched.append({**item, "__rank__": rank})

    enriched.sort(key=lambda x: x["__rank__"], reverse=True)

    # 按类别分桶，交替抽取
    from collections import defaultdict, deque

    buckets = defaultdict(deque)
    for n in enriched:
        label = n.get("categoryLabel") or get_category_label(
            {
                "meetsStudyAbroadThreshold": n.get("meetsStudyAbroadThreshold"),
                "meetsCompetitionThreshold": n.get("meetsCompetitionThreshold"),
                "meetsAcademicThreshold": n.get("meetsAcademicThreshold"),
                "meetsCareerThreshold": n.get("meetsCareerThreshold"),
                "meetsResourceThreshold": n.get("meetsResourceThreshold"),
            },
            n,
        )
        buckets[label or "其他"].append(n)

    result: List[Dict[str, Any]] = []
    seen = set()
    keys = list(buckets.keys())
    idx = 0
    while len(result) < min(limit, len(enriched)):
        if not keys:
            break
        bucket_key = keys[idx % len(keys)]
        if buckets[bucket_key]:
            item = buckets[bucket_key].popleft()
            if item and item.get("id") not in seen:
                seen.add(item.get("id"))
                result.append(item)
        idx += 1

        # 所有桶均为空则退出
        if all(len(buckets[k]) == 0 for k in keys):
            break

    return result


def get_personalized_news_from_csv(student_id: str, needs_csv_path: str = "student_needs.csv", news_csv_path: str = "analyzed_news.csv") -> List[Dict[str, Any]]:
    # 读取用户需求
    try:
        needs_df = pd.read_csv(needs_csv_path, encoding="utf-8")
        # 学号字段统一为字符串比较
        needs_df["studentid"] = needs_df["studentid"].astype(str)
        user_rows = needs_df[needs_df["studentid"] == str(student_id)].to_dict("records")
    except Exception:
        user_rows = []

    news_rows = _load_news_csv(news_csv_path)
    if not user_rows:
        # 无需求数据则返回通用
        news_rows.sort(key=lambda x: float(x.get("overall_relevance", 0) or 0), reverse=True)
        return news_rows[:50]

    user_needs = user_rows[0]

    # 模型打分（全量取出，再计算）
    personalized: List[Dict[str, Any]] = []
    for news in news_rows:
        calc = calculate_category_formulas(news, user_needs)
        item = {**news, **calc, "source": "model"}
        item["scraped_date"] = _format_date(item.get("scraped_date"))
        personalized.append(item)

    filtered_model = _apply_custom_filters(personalized, user_needs)

    # 基于 student_text 的模糊搜索（在内存列表上做）
    text_results: List[Dict[str, Any]] = []
    text = str(user_needs.get("student_text") or "").strip()
    if text:
        keywords, synonym_sets = _extract_keywords_with_synonyms(text)
        search_terms: List[Tuple[str, str]] = []
        for kw in keywords:
            search_terms.append((kw, kw))
        for s in synonym_sets:
            for syn in s.get("synonyms", []):
                search_terms.append((syn, s.get("original")))

        tmp: List[Dict[str, Any]] = []
        for search_kw, origin_kw in search_terms:
            tmp.extend(_create_search_results_from_list(news_rows, search_kw, origin_kw))

        # 去重 + 增强字段
        seen_ids = set()
        for r in tmp:
            if r["id"] in seen_ids:
                continue
            seen_ids.add(r["id"])
            r["scraped_date"] = _format_date(r.get("scraped_date"))

            freshness = 0
            try:
                if r.get("scraped_date"):
                    nd = datetime.fromisoformat(str(r["scraped_date"]))
                    days = (datetime.now() - nd).days
                    freshness = 3 if days <= 7 else 2 if days <= 30 else 1 if days <= 90 else 0
            except Exception:
                freshness = 0

            r["freshness_score"] = freshness
            r["total_score"] = float(r.get("relevance_score", 0)) + freshness + float(r.get("timeliness", 0) or 0)
            r["source"] = "text"
            text_results.append(r)

        text_results.sort(key=lambda x: x.get("total_score", 0), reverse=True)
        overall_need_val = float(user_needs.get("overall_need", 0) or 0)
        text_cap = 10
        if overall_need_val >= 8:
            text_cap = 15
        elif overall_need_val >= 5:
            text_cap = 12
        text_results = text_results[:text_cap]

    # 合并两路结果
    overall = float(user_needs.get("overall_need", 0) or 0)
    max_total = 40
    if overall >= 8:
        max_total = 60
    elif overall >= 5:
        max_total = 50

    all_news: List[Dict[str, Any]] = []
    seen = set()
    for n in text_results:
        if n["id"] not in seen:
            seen.add(n["id"])
            all_news.append(n)

    for n in filtered_model:
        if n["id"] not in seen and len(all_news) < max_total:
            seen.add(n["id"])
            all_news.append(n)

    def _date_sort_key(x: Dict[str, Any]):
        d = x.get("scraped_date")
        if d:
            try:
                return datetime.fromisoformat(str(d))
            except Exception:
                return datetime.min
        return datetime.min

    all_news.sort(key=_date_sort_key, reverse=True)
    return all_news


# 兼容旧名（若有其他地方调用旧函数）
get_news_from_database = get_news_from_csv
get_personalized_news_from_database = get_personalized_news_from_csv


__all__ = [
    "get_news_from_csv",
    "get_personalized_news_from_csv",
    "get_news_from_database",
    "get_personalized_news_from_database",
]


