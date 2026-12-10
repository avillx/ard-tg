from typing import TYPE_CHECKING, override

import telebot.formatting as fmt

from ardtg.domain.chat import (
    CompactionEvent,
    CompletionEvent,
    CompletionMistakeEvent,
    ErrorEvent,
    EventHandler,
    LoopExitEvent,
    ProvidedToolCallEvent,
    Tool,
    ToolCall,
    ToolErrorEvent,
    ToolResultEvent,
)

if TYPE_CHECKING:
    from ardtg.domain.tool import ToolExecutor
    from ardtg.telegram.rich_message import RichMessage
    from ardtg.telegram.typing_action import TypingAction


_TOOL_ARG_REPRESENT_LENGHT = 50
GATEWAY_TOOL_PREFIX = "tg_"


class TelegramEventHandler(EventHandler):
    """Event handler that renders agent responses as Telegram rich messages."""

    _rich_message: RichMessage
    _tool_executor: ToolExecutor
    _tools: list[Tool]
    _typing: TypingAction

    def __init__(
        self,
        rich_msg: RichMessage,
        tool_executor: ToolExecutor,
        tools: list[Tool],
        typing: TypingAction,
    ) -> None:
        super().__init__()
        self._tools = tools
        self._typing = typing
        self._rich_message = rich_msg
        self._tool_executor = tool_executor

    @override
    def process_completion(self, event: CompletionEvent) -> None:
        completion_text = f"\n\n{event.completion}"

        for call in event.tool_calls:
            if call.tool.startswith(GATEWAY_TOOL_PREFIX):
                continue
            completion_text += f"\n{tool_call_repr(call)}"

        self._rich_message.extend_draft(completion_text)

    @override
    def process_completion_mistake(self, event: CompletionMistakeEvent) -> None:
        warn = f"\n\n⚠️ agent make mistake: {fmt.escape_markdown(event.cause)}"
        self._rich_message.extend_draft(warn)

    @override
    def process_compaction(self, event: CompactionEvent) -> None:
        self._rich_message.extend_draft("\n\n⚠️ session compacted")

    @override
    def process_tool_error(self, event: ToolErrorEvent) -> None:
        warn = f"\n\n⚠️ tool error: {fmt.escape_markdown(event.cause)}"
        self._rich_message.extend_draft(warn)

    @override
    def process_loop_exit(self, event: LoopExitEvent) -> None:
        self._typing.stop_typing()

        if isinstance(event.cause, str) and event.cause != "":
            self._rich_message.send_final_message(f"\n\n⚠️ errors occured: {event.cause}")
            return

        self._rich_message.send_final_message()

    @override
    def process_tool_result(self, event: ToolResultEvent) -> None:
        pass

    @override
    def process_provided_toolcall(self, event: ProvidedToolCallEvent) -> None:
        self._tool_executor.process_provided_toolcall(self._tools, event)

    @override
    def process_error(self, err: ErrorEvent) -> None:
        msg = f"\n\n⚠️ agent error: {fmt.escape_markdown(err.cause)}"
        self._rich_message.extend_draft(msg)


def tool_call_repr(call: ToolCall) -> str:
    call_repr = f"{fmt.escape_markdown(call.tool)}:\n"

    for k, v in call.args.items():  # pyright: ignore[reportAny] - ensure tool scheme is not possible
        arg_repr = f"{k} = {v}" if hasattr(v, "__repr__") else f"{k}"  # pyright: ignore[reportAny]
        if len(arg_repr) > _TOOL_ARG_REPRESENT_LENGHT:
            arg_repr = f"{arg_repr[:_TOOL_ARG_REPRESENT_LENGHT]}..."

        call_repr += f"\n- {fmt.escape_markdown(arg_repr)}"

    return call_repr
