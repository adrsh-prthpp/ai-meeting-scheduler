"""Mock booking node for confirmed meeting slots."""

from datetime import datetime

from src.state import MeetingSchedulerState
from src.tools import book_meeting


def book_confirmed_slot_node(state: MeetingSchedulerState) -> dict[str, object]:
    meeting_details = state.get("meeting_details")
    selected_slot_index = state.get("selected_slot_index")
    candidate_slots = state.get("candidate_slots", [])

    if meeting_details is None:
        return {
            "booking_result": None,
            "error": "Meeting details are required before booking.",
        }
    if selected_slot_index is None:
        return {
            "booking_result": None,
            "error": "A confirmed slot index is required before booking.",
        }
    if selected_slot_index < 0 or selected_slot_index >= len(candidate_slots):
        return {
            "booking_result": None,
            "error": "Confirmed slot index is out of range.",
        }

    try:
        start = datetime.fromisoformat(candidate_slots[selected_slot_index])
    except ValueError:
        return {
            "booking_result": None,
            "error": "Selected candidate slot is invalid.",
        }

    booking_result = book_meeting(
        meeting_details.participant,
        start,
        meeting_details.duration_minutes,
    )

    return {
        "booking_result": booking_result,
        "awaiting_confirmation": False,
        "response": booking_result["reason"],
        "error": None,
    }
