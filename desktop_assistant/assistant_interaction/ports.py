"""Business boundaries intentionally left for calendar and meeting implementations."""

from __future__ import annotations

from typing import Any, Protocol


class SchedulePlannerPort(Protocol):
    """Owns schedule extraction, planning and external calendar write-back."""

    def build_plan(self, request: dict[str, Any]) -> dict[str, Any]:
        """Return a plan draft. This method must not write to an external calendar."""

    def apply_confirmed_change(self, change: dict[str, Any]) -> dict[str, Any]:
        """Write a user-confirmed schedule change and return its result."""


class MeetingNotesPort(Protocol):
    """Owns recording, transcription and meeting-summary processing."""

    def start_recording(self, request: dict[str, Any]) -> dict[str, Any]:
        """Start an explicitly user-requested recording session."""

    def stop_recording(self, recording_id: str) -> dict[str, Any]:
        """Stop the active recording session."""

    def create_summary(self, recording_id: str) -> dict[str, Any]:
        """Create a meeting-summary draft for the specified recording."""
