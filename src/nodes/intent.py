"""Intent classification and routing nodes."""

from app.models import IntentResult
from src.llm import get_llm
from src.prompts.intent import build_intent_prompt
from src.state import MeetingSchedulerState


def classify_intent_node(state: MeetingSchedulerState) -> dict[str, object]:
    message = state["message"]
    classifier = get_llm().with_structured_output(IntentResult)

    try:
        result = classifier.invoke(build_intent_prompt(message))
        intent_result = IntentResult.model_validate(result)
    except Exception:
        return {
            "intent_result": None,
            "error": "Could not classify user intent.",
        }

    return {
        "intent_result": intent_result,
        "error": None,
    }


def route_by_intent(state: MeetingSchedulerState) -> str:
    intent_result = state.get("intent_result")
    if intent_result is None:
        raise ValueError("intent_result is required for routing")

    return intent_result.intent


def cancel_node(state: MeetingSchedulerState) -> dict[str, object]:
    return {"response": "Canceling meetings is not implemented yet."}


def reschedule_node(state: MeetingSchedulerState) -> dict[str, object]:
    return {"response": "Rescheduling meetings is not implemented yet."}


def check_availability_placeholder_node(
    state: MeetingSchedulerState,
) -> dict[str, object]:
    return {"response": "Availability-only requests are not implemented yet."}
