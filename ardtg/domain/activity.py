from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Protocol

from ardtg.domain.error import ARDTGError


class ActivityError(ARDTGError):
    def __init__(self, cause: str) -> None:
        super().__init__("Activity:", cause)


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

    def __init__(self, repo: ActivityRepo) -> None:
        self._repo = repo

    def get_today_activity(self) -> list[ActivityRecord]:
        today = datetime.now(UTC)
        try:
            activity = self._repo.get_activity(from_=today)
        except Exception as err:
            raise ActivityError(str(err)) from err
        return activity
