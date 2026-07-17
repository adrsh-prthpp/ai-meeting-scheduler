"""Prompt text for meeting detail extraction."""


def build_meeting_details_prompt(
    message: str,
    current_date: str,
    requester_timezone: str,
) -> str:
    return (
        f"Today is {current_date}.\n\n"
        f"Interpret requested times in {requester_timezone}.\n\n"
        "Extract the meeting details from the user's scheduling request.\n"
        "Resolve relative dates like tomorrow or next Tuesday using today's "
        "date.\n"
        "Extract only these fields: required_participants, requested_date, "
        "requested_time, and duration_minutes.\n"
        "For the current MVP, required_participants must contain exactly one "
        "invitee email.\n"
        "Do not guess missing details.\n\n"
        f"User message: {message}"
    )
