"""Requester approval nodes for invitee-selected alternative slots."""

from src.state import MeetingSchedulerState


def validate_requester_response_node(
    state: MeetingSchedulerState,
) -> dict[str, object]:
    """Validate the requester's response to a selected alternative."""

    requester_email = state.get("requester_email")
    responder_email = state.get("responder_email")
    action = state.get("approval_action")
    selected_slot_index = state.get("selected_slot_index")
    candidate_slots = state.get("candidate_slots", [])

    if state.get("awaiting_response_from") != "requester":
        return {
            "approval_validated": False,
            "error": "The workflow is not waiting for a requester response.",
        }
    if requester_email is None:
        return {
            "approval_validated": False,
            "error": "Requester email is required.",
        }
    if responder_email is None:
        return {
            "approval_validated": False,
            "error": "Responder email is required.",
        }
    if responder_email.casefold() != requester_email.casefold():
        return {
            "approval_validated": False,
            "error": "Only the requester can respond to this alternative.",
        }
    if state.get("proposal_type") != "alternative":
        return {
            "approval_validated": False,
            "error": "Requester approval requires an alternative proposal.",
        }
    if selected_slot_index is None:
        return {
            "approval_validated": False,
            "error": "The invitee must select an alternative first.",
        }
    if selected_slot_index < 0 or selected_slot_index >= len(candidate_slots):
        return {
            "approval_validated": False,
            "error": "Selected alternative index is out of range.",
        }
    if action not in {"confirm", "reject"}:
        return {
            "approval_validated": False,
            "error": "Approval action must be confirm or reject.",
        }

    return {
        "approval_validated": True,
        "error": None,
    }


def route_after_requester_response(state: MeetingSchedulerState) -> str:
    """Route a validated requester response."""

    if state.get("approval_validated") is not True:
        return "invalid_response"
    if state.get("approval_action") == "confirm":
        return "confirm_alternative"
    if state.get("approval_action") == "reject":
        return "reject_alternative"

    return "invalid_response"


def end_requester_rejection_node(
    state: MeetingSchedulerState,
) -> dict[str, object]:
    """End scheduling when the requester rejects the selected alternative."""

    return {
        "awaiting_response_from": None,
        "booking_result": None,
        "response": (
            "The requester rejected the selected alternative. "
            "Scheduling ended."
        ),
        "error": None,
    }
