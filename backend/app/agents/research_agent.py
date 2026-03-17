"""深度研究 Agent — StateGraph

状态图定义见 specs/0002-design.md §8.1
节点顺序：
  check_cold_start → (cold_start_notify →) generate_plan → plan_review →
  map_researchers → execute_node → search_gap_fill → synthesize_node →
  check_more_nodes → final_synthesize → store_to_vector_db →
  wait_index_ready → notify_complete

实现阶段：Phase 3 (T3.2)
"""

# TODO: Phase 3 (T3.2) — 实现深度研究 Agent StateGraph
#
# from langgraph.graph import StateGraph, END
# from app.agents.shared_state import ResearchState
#
# def build_research_graph(llm, mcp_client):
#     graph = StateGraph(ResearchState)
#     # ... 添加节点和边
#     return graph.compile(checkpointer=get_checkpointer())
