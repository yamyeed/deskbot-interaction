"""WatcheRobot Application entry point for the desktop interaction protocol."""

from __future__ import annotations

import asyncio
import json
from typing import Any

from assistant_interaction.manager import (
    IntegrationUnavailable,
    InteractionError,
    InteractionManager,
)
from watcherobot.application import ApplicationContext


async def main() -> None:
    async with ApplicationContext.from_environment() as app:
        manager = InteractionManager()
        app.logger.info("Desktop assistant interaction layer started")
        while not app.shutdown_requested:
            try:
                frame = await app.desktop.receive(timeout=0.5)
            except TimeoutError:
                continue
            await app.desktop.send(_process_frame(manager, frame))


def _process_frame(manager: InteractionManager, frame: str | bytes) -> str:
    try:
        decoded = frame.decode("utf-8") if isinstance(frame, bytes) else frame
        payload = json.loads(decoded)
        if not isinstance(payload, dict):
            raise InteractionError("Desktop frame must be a JSON object")
        response = manager.handle(payload)
    except (json.JSONDecodeError, InteractionError, IntegrationUnavailable) as exc:
        response: dict[str, Any] = {
            "type": "ui.error",
            "payload": {"message": str(exc)},
        }
    return json.dumps(response, ensure_ascii=False)


if __name__ == "__main__":
    asyncio.run(main())
