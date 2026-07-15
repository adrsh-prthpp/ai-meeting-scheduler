"""Prompt text for intent classification."""


def build_intent_prompt(message: str) -> str:
    return (
        "Classify the user's meeting-scheduler request into exactly one "
        "intent.\n\n"
        "Valid intents:\n"
        "- schedule: user wants to create a new meeting\n"
        "- cancel: user wants to cancel an existing meeting\n"
        "- reschedule: user wants to move an existing meeting\n"
        "- check_availability: user wants to know whether a time is free "
        "without scheduling yet\n\n"
        "Return only the structured intent.\n\n"
        f"User message: {message}"
    )
