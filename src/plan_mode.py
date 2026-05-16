"""Plan mode state machine."""

from enum import Enum


class PlanMode(Enum):
    NORMAL = "normal"
    PLANNING = "planning"


class PlanState:
    def __init__(self):
        self.mode = PlanMode.NORMAL
        self.description = ""

    def enter_planning(self, description: str = "") -> str:
        self.mode = PlanMode.PLANNING
        self.description = description
        msg = "Entered plan mode. Read-only tools available; write tools are blocked."
        if description:
            msg = f"Plan: {description}\n{msg}"
        return msg

    def enter_normal(self) -> str:
        self.mode = PlanMode.NORMAL
        self.description = ""
        return "Exited plan mode. All tools available."

    @property
    def is_planning(self) -> bool:
        return self.mode == PlanMode.PLANNING


# Global singleton
plan_state = PlanState()
