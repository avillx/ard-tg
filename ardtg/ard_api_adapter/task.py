from typing import TYPE_CHECKING, override

import httpx2

from ardtg.ard_api.api.tasks import list_tasks
from ardtg.domain.error import AgentAPIError, AgentConnectionError
from ardtg.domain.task import Task, TasksListService

if TYPE_CHECKING:
    import logging

    from ardtg.ard_api import Client


class AgentAPITaskListAdapter(TasksListService):
    _agent_client: Client

    def __init__(
        self,
        client: Client,
        logger: logging.Logger,
    ) -> None:
        super().__init__(logger)
        self._agent_client = client

    @override
    def _get_list(self) -> list[Task]:
        """Return the tasks configured in the agent."""
        try:
            task_list = list_tasks.sync(
                client=self._agent_client,
            )
        except httpx2.ConnectError as err:
            raise AgentConnectionError(err) from err
        except Exception as err:
            raise AgentAPIError(f"tasks: {err}") from err

        if task_list is None:
            return []

        return [
            Task(
                name=t.name,
                description=t.description,
                recipients=t.recipients,
                request=t.request,
                schedule=t.schedule,
                active=False if not isinstance(t.active, bool) else t.active,
                oneshot=False if not isinstance(t.oneshot, bool) else t.oneshot,
            )
            for t in task_list
        ]
