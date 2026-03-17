"""BKT (Bayesian Knowledge Tracing) 服务

贝叶斯知识追踪算法实现，追踪用户对各知识点的掌握概率。

核心公式（见 specs/0003-implementation-plan.md §T1.3）：
  P(L_t) = P(L_{t-1}|obs) + (1 - P(L_{t-1}|obs)) * P(T)

参数说明：
  p_l0 — 先验知识概率（0.1）
  p_t  — 学习转换概率（0.3）
  p_g  — 猜测概率（0.2）
  p_s  — 失误概率（0.1）
  p_lt — 当前掌握概率

实现阶段：Phase 1 (T1.3)
"""

from __future__ import annotations


def _bayes_update(
    p_lt_prev: float,
    p_t: float,
    p_g: float,
    p_s: float,
    correct: bool,
) -> float:
    """BKT 核心更新公式（纯数学计算，无 DB 依赖）

    Args:
        p_lt_prev: 上一时刻掌握概率
        p_t: 学习转换概率
        p_g: 猜测概率
        p_s: 失误概率
        correct: 本次回答是否正确

    Returns:
        更新后的掌握概率 P(L_t)
    """
    if correct:
        p_obs = p_lt_prev * (1 - p_s) + (1 - p_lt_prev) * p_g
        if p_obs == 0:
            return p_lt_prev
        p_lt_given_obs = (p_lt_prev * (1 - p_s)) / p_obs
    else:
        p_obs = p_lt_prev * p_s + (1 - p_lt_prev) * (1 - p_g)
        if p_obs == 0:
            return p_lt_prev
        p_lt_given_obs = (p_lt_prev * p_s) / p_obs

    return p_lt_given_obs + (1 - p_lt_given_obs) * p_t


# TODO: Phase 1 (T1.3) — 实现 BKT 数据库操作
#
# async def initialize_bkt_state(user_id, knowledge_node_id, domain_level) -> BKTState:
#     """创建初始 BKT 记录"""
#     ...
#
# async def update_bkt(user_id, knowledge_node_id, score: float) -> BKTState:
#     """贝叶斯后验更新 P(L_t)，带乐观锁"""
#     correct = score >= 0.6
#     ...
#
# async def get_bkt_state(user_id, knowledge_node_id) -> BKTState | None:
#     """查询当前掌握概率"""
#     ...
#
# async def check_needs_review(user_id, threshold=0.75) -> list[str]:
#     """返回低于阈值的知识点 ID 列表"""
#     ...
