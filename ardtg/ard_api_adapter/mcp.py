from typing import TYPE_CHECKING, override

from ardtg.ard_api.api.mcp import list_mcp_servers
from ardtg.domain.mcp import MCPError, MCPRepo

if TYPE_CHECKING:
    import logging

    from ardtg.ard_api import Client


class AgentAPIMCPListAdapter(MCPRepo):
    _logger: logging.Logger
    _agent_client: Client

    def __init__(
        self,
        client: Client,
        logger: logging.Logger,
    ) -> None:
        self._logger = logger.getChild("AgentAPI.MCP")
        self._agent_client = client

    @override
    def mcp_list(self) -> list[str]:
        """Return the MCP servers known to the agent."""
        self._logger.info("MCP servers requested")

        try:
            mcp_servers = list_mcp_servers.sync(client=self._agent_client)
        except Exception as err:
            raise MCPError() from err

        if mcp_servers is None:
            return []

        result: list[str] = []
        for mcp_id in mcp_servers.additional_properties:
            result.append(mcp_id)

        return result
