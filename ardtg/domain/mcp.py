from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

from ardtg.domain.error import ARDTGError

if TYPE_CHECKING:
    import logging


class MCPError(ARDTGError):
    def __init__(self, exception: Exception) -> None:
        super().__init__("MCP:", str(exception))


class MCPList(ABC):
    _logger: logging.Logger

    def __init__(self, logger: logging.Logger) -> None:
        super().__init__()
        self._logger = logger.getChild("MCP")

    @abstractmethod
    def _load_mcp_list(self) -> list[str]:
        pass

    def mcp_list(self) -> list[str]:
        self._logger.info("mcp list requested")

        try:
            mcps = self._load_mcp_list()
        except Exception as err:
            raise MCPError(err) from err

        return mcps
