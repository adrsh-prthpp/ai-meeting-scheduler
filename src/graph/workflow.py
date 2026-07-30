"""LangGraph workflow wiring for the meeting scheduler."""

from functools import partial

from langgraph.graph import END, START, StateGraph

from src.calendar_provider import (
    CalendarAvailabilityProvider,
    DEFAULT_CALENDAR_PROVIDER,
)
from src.nodes.approval import (
    end_invitee_rejection_node,
    handoff_alternative_to_requester_node,
    route_after_approval_response,
    validate_approval_response_node,
)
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
from src.nodes.requester_approval import (
    end_requester_rejection_node,
    route_after_requester_response,
    validate_requester_response_node,
)
from src.state import MeetingSchedulerState


def build_graph(
    provider: CalendarAvailabilityProvider = DEFAULT_CALENDAR_PROVIDER,
):
    graph = StateGraph(MeetingSchedulerState)

    graph.add_node("classify_intent", classify_intent_node)
    graph.add_node("extract_meeting_details", extract_meeting_details_node)
    graph.add_node(
        "check_availability",
        partial(check_availability_node, provider=provider),
    )
    graph.add_node("request_confirmation", request_confirmation_node)
    graph.add_node(
        "find_alternative_slots",
        partial(find_alternative_slots_node, provider=provider),
    )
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


def build_confirmation_graph(
    provider: CalendarAvailabilityProvider = DEFAULT_CALENDAR_PROVIDER,
):
    graph = StateGraph(MeetingSchedulerState)

    graph.add_node(
        "book_confirmed_slot",
        partial(book_confirmed_slot_node, provider=provider),
    )
    graph.add_edge(START, "book_confirmed_slot")
    graph.add_edge("book_confirmed_slot", END)

    return graph.compile()


def build_approval_response_graph(
    provider: CalendarAvailabilityProvider = DEFAULT_CALENDAR_PROVIDER,
):
    """Validate Person B's response before rejection handling or booking."""

    graph = StateGraph(MeetingSchedulerState)
    confirmation_graph = build_confirmation_graph(provider=provider)

    graph.add_node("validate_approval_response", validate_approval_response_node)
    graph.add_node("book_confirmed_slot", confirmation_graph)
    graph.add_node(
        "handoff_alternative_to_requester",
        handoff_alternative_to_requester_node,
    )
    graph.add_node(
        "find_alternatives_after_invitee_rejection",
        partial(find_alternative_slots_node, provider=provider),
    )
    graph.add_node("end_invitee_rejection", end_invitee_rejection_node)

    graph.add_edge(START, "validate_approval_response")
    graph.add_conditional_edges(
        "validate_approval_response",
        route_after_approval_response,
        {
            "confirm_original": "book_confirmed_slot",
            "handoff_to_requester": "handoff_alternative_to_requester",
            "find_alternatives": "find_alternatives_after_invitee_rejection",
            "end_rejected_alternatives": "end_invitee_rejection",
            "invalid_response": END,
        },
    )
    graph.add_edge("book_confirmed_slot", END)
    graph.add_edge("handoff_alternative_to_requester", END)
    graph.add_edge("find_alternatives_after_invitee_rejection", END)
    graph.add_edge("end_invitee_rejection", END)

    return graph.compile()


def build_requester_response_graph(
    provider: CalendarAvailabilityProvider = DEFAULT_CALENDAR_PROVIDER,
):
    """Validate Person A's response to an invitee-selected alternative."""

    graph = StateGraph(MeetingSchedulerState)
    confirmation_graph = build_confirmation_graph(provider=provider)

    graph.add_node(
        "validate_requester_response",
        validate_requester_response_node,
    )
    graph.add_node("book_confirmed_alternative", confirmation_graph)
    graph.add_node(
        "end_requester_rejection",
        end_requester_rejection_node,
    )

    graph.add_edge(START, "validate_requester_response")
    graph.add_conditional_edges(
        "validate_requester_response",
        route_after_requester_response,
        {
            "confirm_alternative": "book_confirmed_alternative",
            "reject_alternative": "end_requester_rejection",
            "invalid_response": END,
        },
    )
    graph.add_edge("book_confirmed_alternative", END)
    graph.add_edge("end_requester_rejection", END)

    return graph.compile()
