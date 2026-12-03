from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

from ardtg.domain.chat import NO_IMAGE_URL, ContentPart, ProvidedToolCallEvent, Tool, ToolResult
from ardtg.domain.error import ARDTGError

if TYPE_CHECKING:
    import logging


class ToolExecutionError(ARDTGError):
    def __init__(self, *causes: str) -> None:
        super().__init__("Tool execution:", *causes)


class ToolSendResultError(ToolExecutionError):
    def __init__(self, exception: Exception) -> None:
        super().__init__("tool executed, but result is not sended.", str(exception))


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
                self._logger.warning("tool execution failed. %s", err)
                text_result = str(err)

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
            raise ToolSendResultError(err) from err
