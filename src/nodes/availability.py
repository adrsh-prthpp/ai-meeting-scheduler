"""Availability-checking node for the meeting scheduler."""

from datetime import datetime

from src.state import MeetingSchedulerState
from src.tools import check_availability, find_alternative_slots


def check_availability_node(state: MeetingSchedulerState) -> dict[str, object]:
    meeting_details = state.get("meeting_details")
    if meeting_details is None:
        return {
            "availability_result": None,
            "error": "Meeting details are required before checking availability.",
        }

    requested_start = datetime.combine(
        meeting_details.requested_date,
        meeting_details.requested_time,
    )
    availability_result = check_availability(
        requested_start,
        meeting_details.duration_minutes,
    )

    return {
        "availability_result": availability_result,
        "error": None,
    }


def route_after_availability(state: MeetingSchedulerState) -> str:
    availability_result = state.get("availability_result")
    if not isinstance(availability_result, dict):
        return "availability_error"

    available = availability_result.get("available")
    if available is True:
        return "request_confirmation"
    if available is False:
        return "find_alternative_slots"

    return "availability_error"


def request_confirmation_node(state: MeetingSchedulerState) -> dict[str, object]:
    availability_result = state.get("availability_result")
    if not isinstance(availability_result, dict):
        return {
            "candidate_slots": [],
            "awaiting_confirmation": False,
            "error": "Availability result is required before requesting confirmation.",
        }

    requested_start = availability_result.get("requested_start")
    if not isinstance(requested_start, datetime):
        return {
            "candidate_slots": [],
            "awaiting_confirmation": False,
            "error": "Requested start time is required before requesting confirmation.",
        }

    return {
        "candidate_slots": [requested_start.isoformat()],
        "awaiting_confirmation": True,
        "response": "That time is available. Confirm option 0 to book it.",
        "error": None,
    }


def find_alternative_slots_node(state: MeetingSchedulerState) -> dict[str, object]:
    availability_result = state.get("availability_result")
    meeting_details = state.get("meeting_details")

    if not isinstance(availability_result, dict) or meeting_details is None:
        return {
            "candidate_slots": [],
            "awaiting_confirmation": False,
            "error": "Availability result is required before finding alternatives.",
        }

    requested_start = availability_result.get("requested_start")
    if not isinstance(requested_start, datetime):
        return {
            "candidate_slots": [],
            "awaiting_confirmation": False,
            "error": "Requested start time is required before finding alternatives.",
        }

    result = find_alternative_slots(
        requested_start,
        meeting_details.duration_minutes,
    )
    alternatives = result["alternatives"]
    candidate_slots = [slot["start"].isoformat() for slot in alternatives]

    if not candidate_slots:
        return {
            "candidate_slots": [],
            "awaiting_confirmation": False,
            "response": "The requested time is unavailable, and no alternatives were found.",
            "error": None,
        }

    return {
        "candidate_slots": candidate_slots,
        "awaiting_confirmation": True,
        "response": "The requested time is unavailable. Here are some alternatives.",
        "error": None,
    }
