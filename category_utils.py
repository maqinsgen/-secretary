"""
分类工具函数（Python 版），与 Node 版 `categoryUtils.js` 行为等价。
"""

from typing import Dict, Any


def _to_number(value: Any, default: float = 0.0) -> float:
    try:
        if value is None:
            return default
        return float(value)
    except Exception:
        return default


def calculate_category_formulas(news: Dict[str, Any], user_needs: Dict[str, Any]) -> Dict[str, Any]:
    """
    计算每个类别的分数与阈值命中情况；与 JS 版保持一致。

    :param news: 单条新闻记录（来自 DB 的字段）
    :param user_needs: 学生需求记录（来自 DB 的字段）
    :return: 计算后的聚合结果（含 formula 分、阈值命中、个性化总分、质量分、类别标签等）
    """

    study_abroad_score = _to_number(news.get("study_abroad_score"))
    competition_score = _to_number(news.get("competition_score"))
    academic_value = _to_number(news.get("academic_value"))
    career_value = _to_number(news.get("career_value"))
    timeliness = _to_number(news.get("timeliness"))
    audience_breadth = _to_number(news.get("audience_breadth"))
    resource_value = _to_number(news.get("resource_value"))
    participation_ease = _to_number(news.get("participation_ease"))
    overall_relevance = _to_number(news.get("overall_relevance"))

    study_abroad_need = _to_number(user_needs.get("study_abroad_need"))
    competition_need = _to_number(user_needs.get("competition_need"))
    academic_need = _to_number(user_needs.get("academic_need"))
    career_need = _to_number(user_needs.get("career_need"))
    resource_need = _to_number(user_needs.get("resource_need"))

    # 公式分（与 JS 等价）
    study_abroad_formula = study_abroad_score * 4 + timeliness * 2 + (5 if career_value > 7 else 0)
    competition_formula = competition_score * 4 + timeliness * 2 + (5 if participation_ease > 7 else 0)
    academic_formula = academic_value * 4 + timeliness * 2 + (5 if audience_breadth > 7 else 0)
    career_formula = career_value * 4 + resource_value * 2 + (5 if audience_breadth > 7 else 0)
    resource_formula = resource_value * 4 + participation_ease * 2 + (5 if academic_value > 7 else 0)

    # 阈值（与 JS 等价，提升匹配要求）
    meets_study_abroad_threshold = (
        study_abroad_need > 3 and study_abroad_formula > 22 and study_abroad_score > 6
    )
    meets_competition_threshold = (
        competition_need > 3 and competition_formula > 24 and competition_score > 6
    )
    meets_academic_threshold = (
        academic_need > 3 and academic_formula > 20 and academic_value > 6
    )
    meets_career_threshold = (
        career_need > 3 and career_formula > 20 and career_value > 6
    )
    meets_resource_threshold = (
        resource_need > 3 and resource_formula > 22 and resource_value > 6
    )

    matched_categories = sum(
        [
            1 if meets_study_abroad_threshold else 0,
            1 if meets_competition_threshold else 0,
            1 if meets_academic_threshold else 0,
            1 if meets_career_threshold else 0,
            1 if meets_resource_threshold else 0,
        ]
    )

    personalized_score = 0.0
    if meets_study_abroad_threshold:
        personalized_score += study_abroad_formula / 8.0
    if meets_competition_threshold:
        personalized_score += competition_formula / 8.0
    if meets_academic_threshold:
        personalized_score += academic_formula / 8.0
    if meets_career_threshold:
        personalized_score += career_formula / 8.0
    if meets_resource_threshold:
        personalized_score += resource_formula / 8.0

    # 质量评分（与 JS 等价；overall_relevance 按 0-1 比例乘以 10）
    quality_score = (
        timeliness * 0.4 + audience_breadth * 0.3 + overall_relevance * 10.0 * 0.3
    )

    thresholds = {
        "meetsStudyAbroadThreshold": meets_study_abroad_threshold,
        "meetsCompetitionThreshold": meets_competition_threshold,
        "meetsAcademicThreshold": meets_academic_threshold,
        "meetsCareerThreshold": meets_career_threshold,
        "meetsResourceThreshold": meets_resource_threshold,
    }

    return {
        # 公式分
        "studyAbroadFormula": study_abroad_formula,
        "competitionFormula": competition_formula,
        "academicFormula": academic_formula,
        "careerFormula": career_formula,
        "resourceFormula": resource_formula,

        # 阈值命中
        **thresholds,

        # 汇总指标
        "matchedCategories": matched_categories,
        "personalizedScore": personalized_score,
        "qualityScore": quality_score,

        # 分类标签
        "categoryLabel": get_category_label(thresholds, news),
    }


def get_category_label(thresholds: Dict[str, bool], news: Dict[str, Any]) -> str:
    """
    根据命中阈值与各类最高分给出标签（与 JS 逻辑一致）。
    """
    if thresholds.get("meetsStudyAbroadThreshold"):
        return "留学"
    if thresholds.get("meetsCompetitionThreshold"):
        return "竞赛"
    if thresholds.get("meetsAcademicThreshold"):
        return "学术"
    if thresholds.get("meetsCareerThreshold"):
        return "就业"
    if thresholds.get("meetsResourceThreshold"):
        return "资源"

    scores = {
        "留学": _to_number(news.get("study_abroad_score")),
        "竞赛": _to_number(news.get("competition_score")),
        "学术": _to_number(news.get("academic_value")),
        "就业": _to_number(news.get("career_value")),
        "资源": _to_number(news.get("resource_value")),
    }

    return sorted(scores.items(), key=lambda kv: kv[1], reverse=True)[0][0]


__all__ = ["calculate_category_formulas", "get_category_label"]

"""
category_utils.py - 分类与评分工具（Python 版）

从 JavaScript 版的 categoryUtils.js 移植，供个性化推荐流程使用。
"""
from typing import Dict


def _safe_number(value) -> float:
    try:
        if value is None:
            return 0.0
        return float(value)
    except Exception:
        return 0.0


def calculate_category_formulas(news: Dict, user_needs: Dict) -> Dict:
    """
    计算各类别分数、是否达标、个性化总分与质量分。

    参数:
        news: 数据库取出的新闻字典，包含评分字段
        user_needs: 用户需求字典

    返回:
        dict，包含与 JS 版本一致的键：
          studyAbroadFormula / competitionFormula / academicFormula / careerFormula / resourceFormula
          meetsStudyAbroadThreshold / meetsCompetitionThreshold / meetsAcademicThreshold / meetsCareerThreshold / meetsResourceThreshold
          matchedCategories / personalizedScore / qualityScore / categoryLabel
    """

    study_abroad_score = _safe_number(news.get("study_abroad_score"))
    competition_score = _safe_number(news.get("competition_score"))
    academic_value = _safe_number(news.get("academic_value"))
    career_value = _safe_number(news.get("career_value"))
    timeliness = _safe_number(news.get("timeliness"))
    audience_breadth = _safe_number(news.get("audience_breadth"))
    resource_value = _safe_number(news.get("resource_value"))
    participation_ease = _safe_number(news.get("participation_ease"))
    overall_relevance = _safe_number(news.get("overall_relevance"))

    # 公式分数（与 JS 基本一致）
    study_abroad_formula = study_abroad_score * 4 + timeliness * 2 + (5 if career_value > 7 else 0)
    competition_formula = competition_score * 4 + timeliness * 2 + (5 if participation_ease > 7 else 0)
    academic_formula = academic_value * 4 + timeliness * 2 + (5 if audience_breadth > 7 else 0)
    career_formula = career_value * 4 + resource_value * 2 + (5 if audience_breadth > 7 else 0)
    resource_formula = resource_value * 4 + participation_ease * 2 + (5 if academic_value > 7 else 0)

    # 用户需求
    study_abroad_need = _safe_number(user_needs.get("study_abroad_need"))
    competition_need = _safe_number(user_needs.get("competition_need"))
    academic_need = _safe_number(user_needs.get("academic_need"))
    career_need = _safe_number(user_needs.get("career_need"))
    resource_need = _safe_number(user_needs.get("resource_need"))

    # 阈值（与 JS 版一致）
    meets_study_abroad_threshold = (
        study_abroad_need > 3 and study_abroad_formula > 22 and study_abroad_score > 6
    )
    meets_competition_threshold = (
        competition_need > 3 and competition_formula > 24 and competition_score > 6
    )
    meets_academic_threshold = (
        academic_need > 3 and academic_formula > 20 and academic_value > 6
    )
    meets_career_threshold = (
        career_need > 3 and career_formula > 20 and career_value > 6
    )
    meets_resource_threshold = (
        resource_need > 3 and resource_formula > 22 and resource_value > 6
    )

    matched_categories = sum(
        1
        for v in [
            meets_study_abroad_threshold,
            meets_competition_threshold,
            meets_academic_threshold,
            meets_career_threshold,
            meets_resource_threshold,
        ]
        if v
    )

    personalized_score = 0.0
    if meets_study_abroad_threshold:
        personalized_score += study_abroad_formula / 8.0
    if meets_competition_threshold:
        personalized_score += competition_formula / 8.0
    if meets_academic_threshold:
        personalized_score += academic_formula / 8.0
    if meets_career_threshold:
        personalized_score += career_formula / 8.0
    if meets_resource_threshold:
        personalized_score += resource_formula / 8.0

    quality_score = (
        timeliness * 0.4 + audience_breadth * 0.3 + overall_relevance * 10.0 * 0.3
    )

    category_label = get_category_label(
        {
            "meetsStudyAbroadThreshold": meets_study_abroad_threshold,
            "meetsCompetitionThreshold": meets_competition_threshold,
            "meetsAcademicThreshold": meets_academic_threshold,
            "meetsCareerThreshold": meets_career_threshold,
            "meetsResourceThreshold": meets_resource_threshold,
        },
        news,
    )

    return {
        "studyAbroadFormula": study_abroad_formula,
        "competitionFormula": competition_formula,
        "academicFormula": academic_formula,
        "careerFormula": career_formula,
        "resourceFormula": resource_formula,
        "meetsStudyAbroadThreshold": meets_study_abroad_threshold,
        "meetsCompetitionThreshold": meets_competition_threshold,
        "meetsAcademicThreshold": meets_academic_threshold,
        "meetsCareerThreshold": meets_career_threshold,
        "meetsResourceThreshold": meets_resource_threshold,
        "matchedCategories": matched_categories,
        "personalizedScore": personalized_score,
        "qualityScore": quality_score,
        "categoryLabel": category_label,
    }


def get_category_label(thresholds: Dict, news: Dict) -> str:
    """
    生成分类标签。与 JS 逻辑保持一致。
    """
    if thresholds.get("meetsStudyAbroadThreshold"):
        return "留学"
    if thresholds.get("meetsCompetitionThreshold"):
        return "竞赛"
    if thresholds.get("meetsAcademicThreshold"):
        return "学术"
    if thresholds.get("meetsCareerThreshold"):
        return "就业"
    if thresholds.get("meetsResourceThreshold"):
        return "资源"

    scores = {
        "留学": _safe_number(news.get("study_abroad_score")),
        "竞赛": _safe_number(news.get("competition_score")),
        "学术": _safe_number(news.get("academic_value")),
        "就业": _safe_number(news.get("career_value")),
        "资源": _safe_number(news.get("resource_value")),
    }
    # 取分数最高的类别
    return max(scores.items(), key=lambda kv: kv[1])[0]


__all__ = [
    "calculate_category_formulas",
    "get_category_label",
]


