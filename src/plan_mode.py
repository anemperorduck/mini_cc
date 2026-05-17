"""Plan mode state machine."""

from enum import Enum


class PlanMode(Enum):
    # NORMAL：正常执行；PLANNING：只读研究模式。
    NORMAL = "normal"
    PLANNING = "planning"


class PlanState:
    def __init__(self):
        self.mode = PlanMode.NORMAL
        self.description = ""

    def enter_planning(self, description: str = "") -> str:
        # /plan 会把全局状态切到 PLANNING，Agent 会据此拦截写工具。
        self.mode = PlanMode.PLANNING
        self.description = description
        msg = "Entered plan mode. Read-only tools available; write tools are blocked."
        if description:
            msg = f"Plan: {description}\n{msg}"
        return msg

    def enter_normal(self) -> str:
        # /execute 恢复正常模式，后续写文件/跑命令仍然会走权限确认。
        self.mode = PlanMode.NORMAL
        self.description = ""
        return "Exited plan mode. All tools available."

    @property
    def is_planning(self) -> bool:
        return self.mode == PlanMode.PLANNING


# 全局单例：main.py 和 agent.py import 的都是同一个状态对象。
plan_state = PlanState()
