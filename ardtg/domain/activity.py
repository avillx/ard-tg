from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    import logging


class ActivityError(Exception):
    pass


@dataclass(frozen=True, slots=True)
class ActivityRecord:
    date: str
    content: str


class ActivityRepo(Protocol):
    def get_activity(
        self,
        from_: datetime,
        to: datetime | None = None,
    ) -> list[ActivityRecord]: ...


class TodayActivity:
    _repo: ActivityRepo
    _logger: logging.Logger

    def __init__(self, repo: ActivityRepo, logger: logging.Logger) -> None:
        self._repo = repo
        self._logger = logger.getChild("TodayActivity")

    def get_today_activity(self) -> list[ActivityRecord]:
        today = datetime.now(UTC)
        try:
            activity = self._repo.get_activity(from_=today)
        except Exception as err:
            self._logger.error("activity not recieved. cause: %s", err)
            raise ActivityError(f"activity list not recieved: {err}") from err
        return activity
