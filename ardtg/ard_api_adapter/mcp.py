from typing import TYPE_CHECKING, override

import httpx2

from ardtg.ard_api.api.mcp import list_mcp_servers
from ardtg.domain.error import AgentAPIError, AgentConnectionError
from ardtg.domain.mcp import MCPList

if TYPE_CHECKING:
    import logging

    from ardtg.ard_api import Client


class AgentAPIMCPListAdapter(MCPList):
    _agent_client: Client

    def __init__(self, client: Client, logger: logging.Logger) -> None:
        super().__init__(logger)
        self._agent_client = client

    @override
    def _load_mcp_list(self) -> list[str]:
        """Return the MCP servers known to the agent."""

        try:
            mcp_servers = list_mcp_servers.sync(
                client=self._agent_client,
            )
        except httpx2.ConnectError as err:
            raise AgentConnectionError(err) from err
        except Exception as err:
            raise AgentAPIError(f"mcp: {err}") from err

        if mcp_servers is None:
            return []

        return list(mcp_servers.additional_properties)
