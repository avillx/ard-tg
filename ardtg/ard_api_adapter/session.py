from typing import TYPE_CHECKING

import httpx2

from ardtg.ard_api.api.sessions import create_session
from ardtg.ard_api.models import (
    CreateSessionBody,
    CreateSessionResponse200,
    Error,
    ValidationError,
)
from ardtg.domain.error import AgentAPIError, AgentConnectionError
from ardtg.domain.profile import DEFAULT_PROFILE, ProfileName

if TYPE_CHECKING:
    from ardtg.ard_api import Client


class AgentAPINewSessionAdapter:
    _agent_client: Client

    def __init__(self, agent_client: Client) -> None:
        super().__init__()
        self._agent_client = agent_client

    def new_session(self, profile_name: ProfileName | DEFAULT_PROFILE, instruction: str) -> str:
        """Request a new session from the agent and return its id."""

        profile_name_external = profile_name if profile_name is not DEFAULT_PROFILE else ""
        create_session_request = CreateSessionBody(
            profile_id=profile_name_external,
            instruction=instruction,
        )

        try:
            resp = create_session.sync(
                client=self._agent_client,
                body=create_session_request,
            )

        except httpx2.ConnectError as err:
            raise AgentConnectionError(err) from err
        except Exception as err:
            raise AgentAPIError(f"session: {err}") from err

        match resp:
            case None:
                raise AgentAPIError("agent return no session")

            case ValidationError():
                raise AgentAPIError(f"session: {resp.problems}")

            case Error():
                raise AgentAPIError(f"session: {resp.message}")

            case CreateSessionResponse200():
                return resp.id
