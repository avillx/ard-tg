from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import logging


class TaskError(Exception):
    pass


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
    def _list(self) -> list[Task]:
        pass

    def list(self) -> list[Task]:
        try:
            task_list = self._list()
        except Exception as err:
            self._logger.error("cant get list of tasks. cause: %s", err)
            raise TaskError() from err

        self._logger.info("list recieved")
        return task_list
