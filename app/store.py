"""Temporary in-memory workflow state storage."""

from uuid import uuid4

from src.state import MeetingSchedulerState


class InMemoryWorkflowStore:
    """Store workflow state for the lifetime of one server process."""

    def __init__(self) -> None:
        self._workflows: dict[str, MeetingSchedulerState] = {}

    def create(self, state: MeetingSchedulerState) -> str:
        workflow_id = str(uuid4())
        self._workflows[workflow_id] = state.copy()
        return workflow_id

    def get(self, workflow_id: str) -> MeetingSchedulerState | None:
        state = self._workflows.get(workflow_id)
        if state is None:
            return None

        return state.copy()

    def save(
        self,
        workflow_id: str,
        state: MeetingSchedulerState,
    ) -> bool:
        if workflow_id not in self._workflows:
            return False

        self._workflows[workflow_id] = state.copy()
        return True
