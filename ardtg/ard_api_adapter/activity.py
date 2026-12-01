from typing import TYPE_CHECKING, override

import ardtg.ard_api.models as models
from ardtg.ard_api.api.activity import get_activity
from ardtg.ard_api.types import UNSET
from ardtg.domain.activity import ActivityRecord, ActivityRepo

if TYPE_CHECKING:
    import logging
    from datetime import datetime

    from ardtg.ard_api import Client


class AgentAPIActivityRepoAdapter(ActivityRepo):
    _logger: logging.Logger
    _agent_client: Client

    def __init__(
        self,
        client: Client,
        logger: logging.Logger,
    ) -> None:
        self._logger = logger.getChild("AgentAPI.Activity")
        self._agent_client = client

    @override
    def get_activity(self, from_: datetime, to: datetime | None = None) -> list[ActivityRecord]:
        """Return today's agent activity

        raise on errors abd bad validations
        """
        self._logger.info("Activity requested")
        request = models.GetActivityBody(
            from_=from_,
            to=to if to is not None else UNSET,
        )

        resp = get_activity.sync(
            client=self._agent_client,
            body=request,
        )

        # list[models.ActivityRecord] is only valid result
        # when resp is a list, then no need to handle errors
        if isinstance(resp, list):
            return cast_to_domain(resp)

        handle_errors(resp)
        return []


def cast_to_domain(resp: list[models.ActivityRecord]) -> list[ActivityRecord]:
    result: list[ActivityRecord] = []
    for record in resp:
        result.append(
            ActivityRecord(
                date=record.date,
                content=record.content,
            )
        )

    return result


def handle_errors(resp: models.Error | models.ValidationError | list[models.ActivityRecord] | None):
    match resp:
        case models.ValidationError():
            raise Exception(f"invalid request,{resp.to_dict()}")

        case models.Error():
            raise Exception(f"problem: {resp.message}")

        case _:
            raise Exception("agent api return unexpected result")
