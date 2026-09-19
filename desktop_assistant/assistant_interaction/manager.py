"""Safe interaction state machine for a desktop robot assistant."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import uuid4

from .models import Gesture, InteractionMode, InteractionState, PendingAction, View
from .ports import MeetingNotesPort, SchedulePlannerPort


IntegrationT = TypeVar("IntegrationT")


class InteractionError(ValueError):
    """Raised when a desktop frame is invalid or unsafe for the current state."""


class IntegrationUnavailable(RuntimeError):
    """Raised when a requested business integration has not been connected yet."""


class InteractionManager:
    """Translates desktop and gesture events into a serializable UI state.

    Calendar changes and recording are deliberately excluded from gesture actions.
    The manager can be connected to production service implementations later through
    the ports declared in ``ports.py``.
    """

    _view_order = (View.TODAY, View.SCHEDULE, View.MEETINGS, View.REMINDERS)

    def __init__(
        self,
        *,
        schedule_planner: SchedulePlannerPort | None = None,
        meeting_notes: MeetingNotesPort | None = None,
    ) -> None:
        self._schedule_planner = schedule_planner
        self._meeting_notes = meeting_notes
        self.state = InteractionState()

    def handle(self, frame: Mapping[str, Any]) -> dict[str, Any]:
        event_type = self._required_text(frame, "type")
        payload = self._mapping(frame.get("payload", {}), "payload")

        if event_type == "ui.open_view":
            self._open_view(payload)
        elif event_type == "ui.set_gesture_mode":
            self._set_gesture_mode(payload)
        elif event_type == "gesture.detected":
            self._handle_gesture(payload)
        elif event_type == "plan.request":
            self._request_plan(payload)
        elif event_type == "recording.start":
            self._start_recording(payload)
        elif event_type == "recording.stop":
            self._stop_recording(payload)
        elif event_type == "summary.request":
            self._request_summary(payload)
        elif event_type == "confirmation.resolve":
            self._resolve_confirmation(payload)
        else:
            raise InteractionError(f"Unsupported interaction event: {event_type}")

        self.state.event_log.append(event_type)
        return {"type": "ui.state", "payload": self.state.snapshot()}

    def _open_view(self, payload: Mapping[str, Any]) -> None:
        try:
            self.state.active_view = View(self._required_text(payload, "view"))
        except ValueError as exc:
            raise InteractionError("Unknown view") from exc
        self.state.notice = None
        self.state.detail_target = None
        self.state.robot_feedback = "navigating"

    def _set_gesture_mode(self, payload: Mapping[str, Any]) -> None:
        enabled = payload.get("enabled")
        if not isinstance(enabled, bool):
            raise InteractionError("Gesture mode requires a boolean 'enabled' value")
        self.state.gesture_enabled = enabled
        self.state.notice = "手势识别已开启" if enabled else "手势识别已关闭"
        self.state.robot_feedback = "gesture_ready" if enabled else "idle"

    def _handle_gesture(self, payload: Mapping[str, Any]) -> None:
        if not self.state.gesture_enabled:
            self.state.notice = "请先主动开启手势识别"
            return
        try:
            gesture = Gesture(self._required_text(payload, "gesture"))
        except ValueError as exc:
            raise InteractionError("Unknown gesture") from exc

        if gesture is Gesture.SWIPE_LEFT:
            self._navigate(-1)
        elif gesture is Gesture.SWIPE_RIGHT:
            self._navigate(1)
        elif gesture is Gesture.OPEN_PALM_HOLD:
            self.state.detail_target = "next_item"
            self.state.notice = "已打开下一项详情"
            self.state.robot_feedback = "showing_detail"
        elif gesture is Gesture.PALM_DOWN:
            self.state.gesture_enabled = False
            self.state.detail_target = None
            self.state.notice = "已退出手势识别"
            self.state.robot_feedback = "idle"

    def _navigate(self, direction: int) -> None:
        current = self._view_order.index(self.state.active_view)
        self.state.active_view = self._view_order[(current + direction) % len(self._view_order)]
        self.state.notice = f"已切换至{self._view_label(self.state.active_view)}"
        self.state.robot_feedback = "navigating"

    def _request_plan(self, payload: Mapping[str, Any]) -> None:
        planner = self._require_integration(self._schedule_planner, "日程规划")
        self.state.mode = InteractionMode.PLANNING
        draft = planner.build_plan(dict(payload))
        self._request_confirmation("schedule_change", "确认将计划写入目标日历？", draft)

    def _start_recording(self, payload: Mapping[str, Any]) -> None:
        notes = self._require_integration(self._meeting_notes, "会议录音")
        result = notes.start_recording(dict(payload))
        recording_id = self._required_text(result, "recording_id")
        self.state.mode = InteractionMode.RECORDING
        self.state.notice = "会议录音进行中"
        self.state.detail_target = recording_id
        self.state.robot_feedback = "recording"

    def _stop_recording(self, payload: Mapping[str, Any]) -> None:
        notes = self._require_integration(self._meeting_notes, "会议录音")
        recording_id = self._required_text(payload, "recording_id")
        notes.stop_recording(recording_id)
        self.state.mode = InteractionMode.IDLE
        self.state.notice = "录音已停止，可生成纪要草稿"
        self.state.robot_feedback = "idle"

    def _request_summary(self, payload: Mapping[str, Any]) -> None:
        notes = self._require_integration(self._meeting_notes, "会议纪要")
        recording_id = self._required_text(payload, "recording_id")
        self.state.mode = InteractionMode.SUMMARIZING
        draft = notes.create_summary(recording_id)
        self._request_confirmation("meeting_summary", "确认保存会议纪要草稿？", draft)

    def _resolve_confirmation(self, payload: Mapping[str, Any]) -> None:
        pending = self.state.pending_action
        if pending is None:
            raise InteractionError("There is no pending action to resolve")
        accepted = payload.get("accepted")
        if not isinstance(accepted, bool):
            raise InteractionError("Confirmation requires a boolean 'accepted' value")
        if not accepted:
            self._clear_confirmation("已取消，未修改任何外部数据")
            return
        if pending.kind == "schedule_change":
            planner = self._require_integration(self._schedule_planner, "日程规划")
            planner.apply_confirmed_change(pending.payload)
            self._clear_confirmation("日程变更已确认")
        elif pending.kind == "meeting_summary":
            self._clear_confirmation("会议纪要草稿已确认")
        else:
            raise InteractionError("Unknown pending action")

    def _request_confirmation(self, kind: str, summary: str, payload: dict[str, Any]) -> None:
        self.state.pending_action = PendingAction(
            action_id=str(uuid4()), kind=kind, summary=summary, payload=payload
        )
        self.state.mode = InteractionMode.AWAITING_CONFIRMATION
        self.state.notice = summary
        self.state.robot_feedback = "awaiting_confirmation"

    def _clear_confirmation(self, notice: str) -> None:
        self.state.pending_action = None
        self.state.mode = InteractionMode.IDLE
        self.state.notice = notice
        self.state.robot_feedback = "complete"

    @staticmethod
    def _required_text(mapping: Mapping[str, Any], key: str) -> str:
        value = mapping.get(key)
        if not isinstance(value, str) or not value.strip():
            raise InteractionError(f"'{key}' must be a non-empty string")
        return value.strip()

    @staticmethod
    def _mapping(value: Any, key: str) -> Mapping[str, Any]:
        if not isinstance(value, Mapping):
            raise InteractionError(f"'{key}' must be an object")
        return value

    @staticmethod
    def _require_integration(
        integration: IntegrationT | None, name: str
    ) -> IntegrationT:
        if integration is None:
            raise IntegrationUnavailable(f"{name}接口尚未接入")
        return integration

    @staticmethod
    def _view_label(view: View) -> str:
        return {
            View.TODAY: "今日",
            View.SCHEDULE: "日程",
            View.MEETINGS: "会议",
            View.REMINDERS: "提醒",
        }[view]
