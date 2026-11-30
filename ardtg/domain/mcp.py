from abc import ABC, abstractmethod


class MCPError(Exception):
    pass


class MCPRepo(ABC):
    @abstractmethod
    def mcp_list(self) -> list[str]:
        pass
