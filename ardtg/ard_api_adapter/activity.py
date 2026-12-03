from typing import TYPE_CHECKING, override

import httpx2

from ardtg.ard_api import models
from ardtg.ard_api.api.activity import get_activity
from ardtg.ard_api.types import UNSET
from ardtg.domain.activity import ActivityRecord, ActivityRepo
from ardtg.domain.error import AgentAPIError, AgentConnectionError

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

        try:
            resp = get_activity.sync(
                client=self._agent_client,
                body=request,
            )

        except httpx2.ConnectError as err:
            raise AgentConnectionError(err) from err
        except Exception as err:
            raise AgentAPIError(f"activity: {err}") from err

        # list[models.ActivityRecord] is only valid result
        # when resp is a list, then no need to handle errors
        if isinstance(resp, list):
            return cast_to_domain(resp)

        match resp:
            case models.ValidationError():
                raise AgentAPIError(repr(resp.to_dict()))

            case models.Error():
                raise AgentAPIError(str(resp.message))

            case None:
                raise AgentAPIError("empty response")


def cast_to_domain(resp: list[models.ActivityRecord]) -> list[ActivityRecord]:
    return [
        ActivityRecord(
            date=record.date,
            content=record.content,
        )
        for record in resp
    ]
