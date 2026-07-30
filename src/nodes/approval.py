"""Invitee approval nodes for proposed meeting slots."""

from src.state import MeetingSchedulerState


def validate_approval_response_node(
    state: MeetingSchedulerState,
) -> dict[str, object]:
    """Validate that the expected invitee submitted a usable response."""

    meeting_details = state.get("meeting_details")
    responder_email = state.get("responder_email")
    action = state.get("approval_action")
    submitted_slot_index = state.get("submitted_slot_index")
    candidate_slots = state.get("candidate_slots", [])
    proposal_type = state.get("proposal_type")

    if state.get("awaiting_response_from") != "invitee":
        return {
            "approval_validated": False,
            "error": "The workflow is not waiting for an invitee response.",
        }
    if meeting_details is None:
        return {
            "approval_validated": False,
            "error": "Meeting details are required before processing a response.",
        }
    if responder_email is None:
        return {
            "approval_validated": False,
            "error": "Responder email is required.",
        }
    required_participant = str(meeting_details.required_participants[0])
    if responder_email.casefold() != required_participant.casefold():
        return {
            "approval_validated": False,
            "error": "Only the invited participant can respond to this proposal.",
        }
    if action not in {"confirm", "reject"}:
        return {
            "approval_validated": False,
            "error": "Approval action must be confirm or reject.",
        }
    if proposal_type not in {"original", "alternative"}:
        return {
            "approval_validated": False,
            "error": "Proposal type is required before responding.",
        }
    if action == "confirm":
        if submitted_slot_index is None:
            return {
                "approval_validated": False,
                "error": "A slot must be selected when confirming a proposal.",
            }
        if (
            submitted_slot_index < 0
            or submitted_slot_index >= len(candidate_slots)
        ):
            return {
                "approval_validated": False,
                "error": "Selected slot index is out of range.",
            }

    result: dict[str, object] = {
        "approval_validated": True,
        "error": None,
    }
    if action == "confirm":
        result["selected_slot_index"] = submitted_slot_index

    return result


def route_after_approval_response(state: MeetingSchedulerState) -> str:
    """Route a validated response to booking or rejection handling."""

    if state.get("approval_validated") is not True:
        return "invalid_response"
    if state.get("approval_action") == "reject":
        if state.get("proposal_type") == "original":
            return "find_alternatives"
        if state.get("proposal_type") == "alternative":
            return "end_rejected_alternatives"
        return "invalid_response"
    if state.get("approval_action") != "confirm":
        return "invalid_response"
    if state.get("proposal_type") == "original":
        return "confirm_original"
    if state.get("proposal_type") == "alternative":
        return "handoff_to_requester"

    return "invalid_response"


def handoff_alternative_to_requester_node(
    state: MeetingSchedulerState,
) -> dict[str, object]:
    """Send an invitee-selected alternative back to the requester."""

    selected_slot_index = state.get("selected_slot_index")
    candidate_slots = state.get("candidate_slots", [])

    if (
        selected_slot_index is None
        or selected_slot_index < 0
        or selected_slot_index >= len(candidate_slots)
    ):
        return {
            "awaiting_response_from": None,
            "error": "A valid alternative slot is required for requester approval.",
        }

    selected_slot = candidate_slots[selected_slot_index]
    return {
        "awaiting_response_from": "requester",
        "booking_result": None,
        "response": (
            f"The invitee selected {selected_slot}. "
            "Waiting for requester confirmation."
        ),
        "error": None,
    }


def end_invitee_rejection_node(
    state: MeetingSchedulerState,
) -> dict[str, object]:
    """End scheduling when the invitee rejects generated alternatives."""

    return {
        "selected_slot_index": None,
        "awaiting_response_from": None,
        "booking_result": None,
        "response": "The invitee rejected the alternatives. Scheduling ended.",
        "error": None,
    }
