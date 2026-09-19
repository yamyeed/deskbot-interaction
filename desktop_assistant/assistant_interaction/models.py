"""Domain models owned by the interaction layer."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class View(str, Enum):
    TODAY = "today"
    SCHEDULE = "schedule"
    MEETINGS = "meetings"
    REMINDERS = "reminders"


class InteractionMode(str, Enum):
    IDLE = "idle"
    PLANNING = "planning"
    RECORDING = "recording"
    SUMMARIZING = "summarizing"
    AWAITING_CONFIRMATION = "awaiting_confirmation"


class Gesture(str, Enum):
    SWIPE_LEFT = "swipe_left"
    SWIPE_RIGHT = "swipe_right"
    OPEN_PALM_HOLD = "open_palm_hold"
    PALM_DOWN = "palm_down"


@dataclass(frozen=True)
class PendingAction:
    action_id: str
    kind: str
    summary: str
    payload: dict[str, Any]


@dataclass
class InteractionState:
    active_view: View = View.TODAY
    mode: InteractionMode = InteractionMode.IDLE
    gesture_enabled: bool = False
    notice: str | None = None
    pending_action: PendingAction | None = None
    robot_feedback: str = "idle"
    detail_target: str | None = None
    event_log: list[str] = field(default_factory=list)

    def snapshot(self) -> dict[str, Any]:
        return {
            "activeView": self.active_view,
            "mode": self.mode,
            "gestureEnabled": self.gesture_enabled,
            "notice": self.notice,
            "pendingAction": None
            if self.pending_action is None
            else {
                "id": self.pending_action.action_id,
                "kind": self.pending_action.kind,
                "summary": self.pending_action.summary,
            },
            "robotFeedback": self.robot_feedback,
            "detailTarget": self.detail_target,
        }
