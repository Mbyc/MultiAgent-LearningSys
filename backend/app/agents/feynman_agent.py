"""费曼对话 Agent — StateGraph

状态图定义见 specs/0002-design.md §8.2
节点顺序（Human-in-the-loop）：
  load_context → wait_user_explanation ⟲ student_question →
  evaluate_explanation → (teacher_intervene →) check_depth →
  trigger_summary → save_summary → trigger_eval

实现阶段：Phase 3 (T3.3)
"""

# TODO: Phase 3 (T3.3) — 实现费曼对话 Agent StateGraph（含 interrupt/resume）
#
# from langgraph.graph import StateGraph, END
# from langgraph.types import interrupt, Command
# from app.agents.shared_state import FeynmanState
#
# def wait_user_explanation(state: FeynmanState):
#     user_input = interrupt("等待用户输入解释")
#     return {"messages": state["messages"] + [{"role": "user", "content": user_input}]}
#
# def build_feynman_graph(llm, mcp_client):
#     graph = StateGraph(FeynmanState)
#     # ... 添加节点和边
#     return graph.compile(checkpointer=get_checkpointer())
