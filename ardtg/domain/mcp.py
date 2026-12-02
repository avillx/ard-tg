from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import logging


class MCPError(Exception):
    pass


class MCPList(ABC):
    _logger: logging.Logger

    def __init__(self, logger: logging.Logger) -> None:
        super().__init__()
        self._logger = logger.getChild("MCP")

    @abstractmethod
    def _load_mcp_list(self) -> list[str]:
        pass

    def mcp_list(self) -> list[str]:
        try:
            mcps = self._load_mcp_list()
        except Exception as err:
            self._logger.error("mcp list not recived: %s", err)
            raise MCPError("mcp list not recieved") from err

        self._logger.info("mcp list recived")

        return mcps
