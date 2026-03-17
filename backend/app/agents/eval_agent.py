"""评估 Agent + BKT — StateGraph

状态图定义见 specs/0002-design.md §8.3
节点顺序：
  load_references → score_factual → score_clarity → score_completeness →
  aggregate_score → update_bkt → check_threshold →
  (trigger_review → enqueue_review_task → send_feishu_alert →)
  update_knowledge_map

实现阶段：Phase 3 (T3.5)
"""

# TODO: Phase 3 (T3.5) — 实现评估 Agent + BKT StateGraph
#
# from langgraph.graph import StateGraph, END
# from app.agents.shared_state import EvalState
#
# def build_eval_graph(llm, mcp_client, bkt_service):
#     graph = StateGraph(EvalState)
#     # ... 添加节点和边
#     return graph.compile()
