from typing import TYPE_CHECKING, override

import httpx2

from ardtg.ard_api.api.profiles import list_profiles
from ardtg.domain.error import AgentAPIError, AgentConnectionError
from ardtg.domain.profile import Profile, ProfileRepo

if TYPE_CHECKING:
    from ardtg.ard_api import Client


class AgentAPIProfileAdapter(ProfileRepo):
    _agent_client: Client

    def __init__(self, agent_client: Client) -> None:
        self._agent_client = agent_client

    @override
    def load_profiles(self) -> list[Profile]:

        try:
            resp = list_profiles.sync(
                client=self._agent_client,
            )
        except httpx2.ConnectError as err:
            raise AgentConnectionError(err) from err
        except Exception as err:
            raise AgentAPIError(f"profiles: {err}") from err

        if resp is None:
            raise AgentAPIError("agent respond nothing")

        return [
            Profile(
                name=profile_name,
                description=profile.description if isinstance(profile.description, str) else "",
            )
            for profile_name, profile in resp.additional_properties.items()
        ]
