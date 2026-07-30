# AI Meeting Scheduler

A work-in-progress scheduling agent that uses LangGraph to classify scheduling
requests, extract structured meeting details, compare two calendars, suggest
alternatives, request confirmation, and book an approved slot.

## Why this project

Scheduling is a useful agentic workflow because it combines natural-language
understanding with deterministic business rules and a human approval boundary.
This repository separates LLM-backed interpretation from calendar operations so
the mock provider can later be replaced with Google Calendar or Microsoft Graph.

## Current capabilities

- Classifies schedule, cancel, reschedule, and availability intents
- Extracts validated meeting details with Pydantic
- Checks mutual availability for requester and invitee
- Detects overlapping events
- Searches 30-minute slots within working hours
- Returns up to three alternatives
- Requires confirmation before booking

## Architecture

```text
User request
  -> intent classification
  -> meeting-detail extraction
  -> mutual availability check
     -> proposed slot -> confirmation
     -> conflict -> alternative-slot search
  -> booking workflow
```

`src/graph/workflow.py` defines the LangGraph state machines.
`src/nodes/` contains workflow steps, while `src/tools.py` contains deterministic
calendar logic. `app/models.py` defines API-facing validation models.

## Tech stack

- Python
- LangGraph and LangChain
- OpenAI
- Pydantic
- FastAPI dependencies
- Pytest dependencies

## Setup

```bash
python -m venv .venv
# Windows
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Set `OPENAI_API_KEY` in `.env`. Never commit the populated file.

## Current status

**Work in progress.** The graph and mock two-person calendar logic are present,
but the remote repository does not yet contain a runnable API entry point or a
committed automated test suite. `main.py` and `src/config.py` are placeholders.

## Screenshot / demo

Add a short GIF showing a conflicting request, proposed alternatives, approval,
and final booking once the API or UI is connected.

## Next improvements

- Add a FastAPI entry point and session persistence
- Commit unit and integration tests
- Replace mock calendars with provider adapters
- Add timezone-aware datetimes and weekend/business-calendar rules
- Add idempotency and audit logging for bookings
- Add cancellation and rescheduling implementations
