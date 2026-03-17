"""总结 Agent — StateGraph

节点顺序：
  extract_key_insights → generate_teaching_note →
  store_summary → update_knowledge_node

实现阶段：Phase 3 (T3.4)
"""

# TODO: Phase 3 (T3.4) — 实现总结 Agent StateGraph
#
# from langgraph.graph import StateGraph, END
# from app.agents.shared_state import SummaryState
#
# def build_summary_graph(llm, mcp_client):
#     graph = StateGraph(SummaryState)
#     # ... 添加节点和边
#     return graph.compile()
