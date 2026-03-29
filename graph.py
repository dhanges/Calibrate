from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from state import CalibrateState
from nodes import (
    role_researcher_node,
    resume_gap_analyst_node,
    resume_suggestion_node,
    resume_reformation_node,
    interviewer_node,
    evaluator_node,
)

checkpointer = MemorySaver()

analysis_builder = StateGraph(CalibrateState)

analysis_builder.add_node("role_researcher", role_researcher_node)
analysis_builder.add_node("resume_gap_analyst", resume_gap_analyst_node)

analysis_builder.set_entry_point("role_researcher")
analysis_builder.add_edge("role_researcher", "resume_gap_analyst")
analysis_builder.add_edge("resume_gap_analyst", END)

analysis_graph = analysis_builder.compile()

reform_graph = StateGraph(CalibrateState)

reform_graph.add_node("resume_suggestion", resume_suggestion_node)
reform_graph.add_node("resume_reformation", resume_reformation_node)

reform_graph.set_entry_point("resume_suggestion")
reform_graph.add_edge("resume_suggestion", "resume_reformation")
reform_graph.add_edge("resume_reformation", END)

reform_system = reform_graph.compile()

def should_continue_interview(state: CalibrateState) -> str:
    if state.get("question_count", 0) >= 10:
        return "end"
    return "continue"


interview_graph = StateGraph(CalibrateState)

interview_graph.add_node("interviewer", interviewer_node)
interview_graph.add_node("evaluator", evaluator_node)

interview_graph.set_entry_point("interviewer")
interview_graph.add_edge("interviewer", "evaluator")

interview_graph.add_conditional_edges(
    "evaluator",
    should_continue_interview,
    {
        "continue": "interviewer",
        "end": END,
    }
)

interview_system = interview_graph.compile(
    interrupt_after=["interviewer"],
)
