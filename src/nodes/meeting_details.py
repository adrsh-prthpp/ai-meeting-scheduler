"""Meeting detail extraction node for schedule requests."""

from datetime import datetime
from zoneinfo import ZoneInfo

from app.models import MeetingDetails
from src.llm import get_llm
from src.prompts.meeting_details import build_meeting_details_prompt
from src.state import MeetingSchedulerState


def extract_meeting_details_node(state: MeetingSchedulerState) -> dict[str, object]:
    intent_result = state.get("intent_result")
    if intent_result is None or intent_result.intent != "schedule":
        return {
            "meeting_details": None,
            "error": "Meeting details can only be extracted for schedule requests.",
        }

    requester_timezone = state.get("requester_timezone")
    if requester_timezone is None:
        return {
            "meeting_details": None,
            "error": "Requester timezone is required before extracting details.",
        }

    extractor = get_llm().with_structured_output(MeetingDetails)
    prompt = build_meeting_details_prompt(
        state["message"],
        datetime.now(ZoneInfo(requester_timezone)).date().isoformat(),
        requester_timezone,
    )

    try:
        result = extractor.invoke(prompt)
        meeting_details = MeetingDetails.model_validate(result)
    except Exception:
        return {
            "meeting_details": None,
            "response": "Please provide the invitee email, date, time, and duration.",
            "error": None,
        }

    return {
        "meeting_details": meeting_details,
        "response": None,
        "error": None,
    }


def route_after_extraction(state: MeetingSchedulerState) -> str:
    if not isinstance(state.get("meeting_details"), MeetingDetails):
        return "end"

    return "check_availability"
