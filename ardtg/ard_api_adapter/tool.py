from typing import TYPE_CHECKING, override

from ardtg.ard_api.api.tool_results import resolve_tool_call
from ardtg.ard_api.models import Error, ToolResultPayload
from ardtg.ard_api_adapter.chat import prepare_content_part
from ardtg.domain.error import AgentAPIError, AgentEmptyResponseError
from ardtg.domain.tool import ToolExecutor

if TYPE_CHECKING:
    import logging

    from ardtg.ard_api.client import Client
    from ardtg.domain.chat import ToolResult


class AgentAPIToolExecutorAdapter(ToolExecutor):
    _client: Client

    def __init__(
        self,
        client: Client,
        logger: logging.Logger,
    ) -> None:
        super().__init__(logger)
        self._client = client

    @override
    def _send_result(self, res: ToolResult) -> None:

        cp = prepare_content_part(res.content)

        try:
            response = resolve_tool_call.sync(
                id=res.result_id,
                body=ToolResultPayload(result=cp),
                client=self._client,
            )
        except Exception as err:
            raise AgentAPIError(f"tool execution: {err}") from err

        if isinstance(response, Error):
            raise AgentAPIError(f"{response.message}")

        if response is None:
            raise AgentEmptyResponseError(f"unexpected agent response: result_id: {res.result_id}")
