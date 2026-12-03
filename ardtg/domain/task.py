from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING

from ardtg.domain.error import ARDTGError

if TYPE_CHECKING:
    import logging


class TaskError(ARDTGError):
    def __init__(self, exception: Exception) -> None:
        super().__init__("Tasks:", str(exception))


@dataclass(frozen=True, slots=True)
class Task:
    name: str
    description: str
    recipients: list[str]
    schedule: str
    request: str
    active: bool
    oneshot: bool


class TasksListService(ABC):
    _logger: logging.Logger

    def __init__(self, logger: logging.Logger) -> None:
        super().__init__()
        self._logger = logger.getChild("TasksList")

    @abstractmethod
    def _get_list(self) -> list[Task]: ...

    def get_list(self) -> list[Task]:
        self._logger.info("list requested")
        try:
            task_list = self._get_list()
        except Exception as err:
            raise TaskError(err) from err

        return task_list
