from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

from ardtg.domain.chat import NO_IMAGE_URL, ContentPart, ProvidedToolCallEvent, Tool, ToolResult

if TYPE_CHECKING:
    import logging


class ToolExecutionError(Exception):
    pass


class ToolSendResultError(Exception):
    pass


class ToolExecutor(ABC):
    _logger: logging.Logger

    def __init__(self, logger: logging.Logger) -> None:
        self._logger = logger.getChild("ToolExecutor")

    @abstractmethod
    def _send_result(self, res: ToolResult) -> None:
        pass

    def process_provided_toolcall(self, tools: list[Tool], event: ProvidedToolCallEvent) -> None:

        tool: Tool | None = None
        for t in tools:
            if t.name() == event.tool:
                tool = t

        text_result = f"tool '{event.tool}' is not exist"
        if isinstance(tool, Tool):
            try:
                text_result = tool.execute(event.args)
            except ToolExecutionError as err:
                self._logger.warning("tool execution failed. cause %s", err)
                text_result = f"tool error: {err}"

        content = ContentPart(
            image_url=NO_IMAGE_URL,
            text=text_result,
        )

        result = ToolResult(
            result_id=event.result_id,
            content=[content],
        )

        try:
            self._send_result(result)
        except Exception as err:
            self._logger.error("tool result is not sended. cause: %s", err)
            raise ToolSendResultError("Tool executed, but agent not recieve result") from err
