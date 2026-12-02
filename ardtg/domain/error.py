class GatewayError(Exception):
    """Base exception class from which all gateway errors inherit."""


class AgentAPIError(Exception):
    """Agent API return wrong resonse."""

    def __init__(self, cause: str) -> None:
        super().__init__(f"agent api respond with error: {cause}")


class AgentConnectionError(AgentAPIError):
    """Agent Unreachible"""


class AgentEmptyResponseError(AgentAPIError):
    """Agent Respond nothing"""

    def __init__(self, req: str) -> None:
        super().__init__(f"agent api return empty result. on request: {req}")
