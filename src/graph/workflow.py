"""LangGraph workflow wiring for the meeting scheduler."""

from langgraph.graph import END, START, StateGraph

from src.nodes.booking import book_confirmed_slot_node
from src.nodes.availability import (
    check_availability_node,
    find_alternative_slots_node,
    request_confirmation_node,
    route_after_availability,
)
from src.nodes.intent import (
    cancel_node,
    check_availability_placeholder_node,
    classify_intent_node,
    reschedule_node,
    route_by_intent,
)
from src.nodes.meeting_details import (
    extract_meeting_details_node,
    route_after_extraction,
)
from src.state import MeetingSchedulerState


def build_graph():
    graph = StateGraph(MeetingSchedulerState)

    graph.add_node("classify_intent", classify_intent_node)
    graph.add_node("extract_meeting_details", extract_meeting_details_node)
    graph.add_node("check_availability", check_availability_node)
    graph.add_node("request_confirmation", request_confirmation_node)
    graph.add_node("find_alternative_slots", find_alternative_slots_node)
    graph.add_node("cancel", cancel_node)
    graph.add_node("reschedule", reschedule_node)
    graph.add_node("availability_placeholder", check_availability_placeholder_node)

    graph.add_edge(START, "classify_intent")
    graph.add_conditional_edges(
        "classify_intent",
        route_by_intent,
        {
            "schedule": "extract_meeting_details",
            "cancel": "cancel",
            "reschedule": "reschedule",
            "check_availability": "availability_placeholder",
        },
    )
    graph.add_conditional_edges(
        "extract_meeting_details",
        route_after_extraction,
        {
            "check_availability": "check_availability",
            "end": END,
        },
    )
    graph.add_conditional_edges(
        "check_availability",
        route_after_availability,
        {
            "request_confirmation": "request_confirmation",
            "find_alternative_slots": "find_alternative_slots",
            "availability_error": END,
        },
    )
    graph.add_edge("request_confirmation", END)
    graph.add_edge("find_alternative_slots", END)
    graph.add_edge("cancel", END)
    graph.add_edge("reschedule", END)
    graph.add_edge("availability_placeholder", END)

    return graph.compile()


def build_confirmation_graph():
    graph = StateGraph(MeetingSchedulerState)

    graph.add_node("book_confirmed_slot", book_confirmed_slot_node)
    graph.add_edge(START, "book_confirmed_slot")
    graph.add_edge("book_confirmed_slot", END)

    return graph.compile()
