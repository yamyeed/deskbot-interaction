"""Interaction contracts and state management for the desktop assistant."""

from .manager import InteractionManager
from .ports import MeetingNotesPort, SchedulePlannerPort

__all__ = ["InteractionManager", "MeetingNotesPort", "SchedulePlannerPort"]
