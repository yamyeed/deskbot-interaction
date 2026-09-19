from __future__ import annotations

import unittest
from typing import Any

from assistant_interaction.manager import IntegrationUnavailable, InteractionManager


class FakePlanner:
    def __init__(self) -> None:
        self.applied: list[dict[str, Any]] = []

    def build_plan(self, request: dict[str, Any]) -> dict[str, Any]:
        return {"request": request, "draft_id": "plan-1"}

    def apply_confirmed_change(self, change: dict[str, Any]) -> dict[str, Any]:
        self.applied.append(change)
        return {"status": "saved"}


class InteractionManagerTests(unittest.TestCase):
    def test_gesture_requires_explicit_enablement(self) -> None:
        manager = InteractionManager()

        state = manager.handle(
            {"type": "gesture.detected", "payload": {"gesture": "swipe_right"}}
        )["payload"]

        self.assertEqual("today", state["activeView"])
        self.assertEqual("请先主动开启手势识别", state["notice"])

    def test_gesture_navigates_only_after_enablement(self) -> None:
        manager = InteractionManager()
        manager.handle({"type": "ui.set_gesture_mode", "payload": {"enabled": True}})

        state = manager.handle(
            {"type": "gesture.detected", "payload": {"gesture": "swipe_right"}}
        )["payload"]

        self.assertEqual("schedule", state["activeView"])
        self.assertTrue(state["gestureEnabled"])

    def test_gesture_cannot_create_or_confirm_schedule_changes(self) -> None:
        planner = FakePlanner()
        manager = InteractionManager(schedule_planner=planner)
        manager.handle({"type": "plan.request", "payload": {"date": "2026-09-20"}})
        manager.handle({"type": "ui.set_gesture_mode", "payload": {"enabled": True}})

        state = manager.handle(
            {"type": "gesture.detected", "payload": {"gesture": "open_palm_hold"}}
        )["payload"]

        self.assertEqual("awaiting_confirmation", state["mode"])
        self.assertIsNotNone(state["pendingAction"])
        self.assertEqual([], planner.applied)

    def test_schedule_write_requires_explicit_confirmation(self) -> None:
        planner = FakePlanner()
        manager = InteractionManager(schedule_planner=planner)
        manager.handle({"type": "plan.request", "payload": {"date": "2026-09-20"}})

        manager.handle({"type": "confirmation.resolve", "payload": {"accepted": True}})

        self.assertEqual(1, len(planner.applied))
        self.assertEqual("idle", manager.state.mode)

    def test_unconnected_business_interface_is_explicit(self) -> None:
        manager = InteractionManager()

        with self.assertRaises(IntegrationUnavailable):
            manager.handle({"type": "recording.start", "payload": {"meeting": "weekly"}})


if __name__ == "__main__":
    unittest.main()
