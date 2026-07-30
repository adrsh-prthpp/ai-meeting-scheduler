"""Availability-checking node for the meeting scheduler."""

from datetime import datetime
from zoneinfo import ZoneInfo

from src.calendar_provider import (
    CalendarAvailabilityProvider,
    DEFAULT_CALENDAR_PROVIDER,
)
from src.state import MeetingSchedulerState
from src.tools import check_mutual_availability, find_mutual_alternative_slots


def check_availability_node(
    state: MeetingSchedulerState,
    provider: CalendarAvailabilityProvider = DEFAULT_CALENDAR_PROVIDER,
) -> dict[str, object]:
    meeting_details = state.get("meeting_details")
    requester_email = state.get("requester_email")
    requester_timezone = state.get("requester_timezone")

    if meeting_details is None:
        return {
            "availability_result": None,
            "error": "Meeting details are required before checking availability.",
        }
    if requester_email is None:
        return {
            "availability_result": None,
            "error": "Requester email is required before checking availability.",
        }
    if requester_timezone is None:
        return {
            "availability_result": None,
            "error": "Requester timezone is required before checking availability.",
        }

    requested_start = datetime.combine(
        meeting_details.requested_date,
        meeting_details.requested_time,
        tzinfo=ZoneInfo(requester_timezone),
    )
    required_participant = str(meeting_details.required_participants[0])
    availability_result = check_mutual_availability(
        requester_email,
        required_participant,
        requested_start,
        meeting_details.duration_minutes,
        provider=provider,
    )

    if availability_result["missing_calendars"]:
        return {
            "availability_result": None,
            "error": availability_result["reason"],
        }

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
            "awaiting_response_from": None,
            "error": "Availability result is required before requesting confirmation.",
        }

    requested_start = availability_result.get("requested_start")
    if not isinstance(requested_start, datetime):
        return {
            "candidate_slots": [],
            "awaiting_response_from": None,
            "error": "Requested start time is required before requesting confirmation.",
        }

    return {
        "candidate_slots": [requested_start.isoformat()],
        "proposal_type": "original",
        "awaiting_response_from": "invitee",
        "response": "That time is available. Confirm option 0 to book it.",
        "error": None,
    }


def find_alternative_slots_node(
    state: MeetingSchedulerState,
    provider: CalendarAvailabilityProvider = DEFAULT_CALENDAR_PROVIDER,
) -> dict[str, object]:
    availability_result = state.get("availability_result")
    meeting_details = state.get("meeting_details")
    requester_email = state.get("requester_email")
    rejected_original = (
        state.get("proposal_type") == "original"
        and state.get("approval_action") == "reject"
    )

    if not isinstance(availability_result, dict) or meeting_details is None:
        return {
            "candidate_slots": [],
            "awaiting_response_from": None,
            "error": "Availability result is required before finding alternatives.",
        }
    if requester_email is None:
        return {
            "candidate_slots": [],
            "awaiting_response_from": None,
            "error": "Requester email is required before finding alternatives.",
        }

    requested_start = availability_result.get("requested_start")
    if not isinstance(requested_start, datetime):
        return {
            "candidate_slots": [],
            "awaiting_response_from": None,
            "error": "Requested start time is required before finding alternatives.",
        }

    required_participant = str(meeting_details.required_participants[0])
    result = find_mutual_alternative_slots(
        requester_email,
        required_participant,
        requested_start,
        meeting_details.duration_minutes,
        provider=provider,
    )

    if result["missing_calendars"]:
        return {
            "candidate_slots": [],
            "awaiting_response_from": None,
            "error": result["reason"],
        }

    alternatives = result["alternatives"]
    candidate_slots = [slot["start"].isoformat() for slot in alternatives]

    if not candidate_slots:
        response = (
            "The invitee rejected the original slot, and no mutually "
            "available alternatives were found."
            if rejected_original
            else "The requested time is unavailable, and no alternatives were found."
        )
        return {
            "candidate_slots": [],
            "awaiting_response_from": None,
            "response": response,
            "error": None,
        }

    response = (
        "The invitee rejected the original slot. Here are some alternatives."
        if rejected_original
        else "The requested time is unavailable. Here are some alternatives."
    )
    return {
        "candidate_slots": candidate_slots,
        "proposal_type": "alternative",
        "awaiting_response_from": "invitee",
        "response": response,
        "error": None,
    }
