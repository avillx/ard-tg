import json
from typing import TYPE_CHECKING, Any, Protocol, Self, cast, override

import httpx2

from ardtg.ard_api import models
from ardtg.domain.chat import (
    NO_IMAGE_URL,
    Chat,
    CompactionEvent,
    CompletionEvent,
    CompletionMistakeEvent,
    ConsolidationStatus,
    ContentPart,
    ErrorEvent,
    Event,
    LoopExitEvent,
    ProvidedToolCallEvent,
    SessionStatement,
    Tool,
    ToolArgs,
    ToolCall,
    ToolErrorEvent,
    ToolResultEvent,
)
from ardtg.domain.error import AgentAPIError, AgentConnectionError

EXPECTED_OK_STAUS_CODE = 200

if TYPE_CHECKING:
    import logging
    from collections.abc import Iterator, Mapping

    from ardtg.ard_api import Client
    from ardtg.ard_api.types import Unset
    from ardtg.domain.interruption import Interruptor
    from ardtg.domain.session import SessionID


_DEFAULT_CHAT_STREAM_TIMEOUT = 10000


class EventType(Protocol):
    @classmethod
    def from_dict(cls, data: Mapping[str, Any], /) -> Self: ...  # pyright: ignore[reportExplicitAny]


class UnexpectedStreamStatusCodeError(Exception):
    pass


_EVENT_TYPE_MAP: dict[str, type[EventType]] = {
    models.LoopExitEventType.LOOP_EXIT: models.LoopExitEvent,
    models.CompletionEventType.COMPLETE: models.CompletionEvent,
    models.CompletionMistakeEventType.COMPLETE_MISTAKE: models.CompletionMistakeEvent,
    models.CompactionEventType.COMPACTION: models.CompactionEvent,
    models.ToolErrorEventType.TOOL_ERROR: models.ToolErrorEvent,
    models.ProvidedToolCallEventType.PROVIDED_TOOLCALL: models.ProvidedToolCallEvent,
    models.ToolResultEventType.TOOL_RESULT: models.ToolResultEvent,
}


def cast_data_to_event(data: str) -> EventType:
    raw_str = data.removeprefix("data: ")
    event_dict = json.loads(raw_str)  # pyright: ignore[reportAny]
    event_type_name: str = event_dict.get("type")  # pyright: ignore[reportAny]
    event_type = _EVENT_TYPE_MAP.get(event_type_name)
    if event_type is None:
        raise ValueError(f"unknown result type {event_type_name}")
    return event_type.from_dict(event_dict)  # pyright: ignore[reportAny]


def cast_data_to_error(data: str) -> EventType:
    raw_str = data.removeprefix("error: ")
    error_dict = json.loads(raw_str)  # pyright: ignore[reportAny]
    return models.Error.from_dict(error_dict)  # pyright: ignore[reportAny]


class StopStream:
    pass


def determine_response(data: str) -> EventType | StopStream:
    if "data: [DONE]" in data:
        return StopStream()

    if data.startswith("data:"):
        return cast_data_to_event(data)

    if data.startswith("error:"):
        return cast_data_to_error(data)

    raise ValueError("unknown data. expect start with 'data:' or 'error:' ")


def cast_tool_args(
    external: models.ProvidedToolCallEventArgs | models.ToolCallArgs | str | Unset,
) -> ToolArgs:

    if isinstance(external, models.ToolCallArgs):
        return external.to_dict()

    if isinstance(external, models.ProvidedToolCallEventArgs):
        return external.to_dict()

    if isinstance(external, str):
        res = json.loads(external)  # pyright: ignore[reportAny]
        if not isinstance(res, dict):
            raise TypeError(f"expected dictionary, got: {type(external).__name__}")
        return cast("ToolArgs", res)

    return {}


def cast_tool_calls(external: list[models.ToolCall]) -> list[ToolCall]:
    return [
        ToolCall(
            args=cast_tool_args(e.args),
            tool=e.tool,
        )
        for e in external
    ]


def cast_to_str(external: str | Unset) -> str:
    return external if isinstance(external, str) else ""


def cast_image_url_to_str(external: str | Unset) -> str | NO_IMAGE_URL:
    return external if isinstance(external, str) else NO_IMAGE_URL


def cast_content_parts(extenral: list[models.ContentPart]) -> list[ContentPart]:
    return [
        ContentPart(
            text=cast_to_str(e.text),
            image_url=cast_image_url_to_str(e.image_url),
        )
        for e in extenral
    ]


def cast_to_internal(externtal_event: EventType) -> Event:  # noqa: PLR0911
    match externtal_event:
        case models.LoopExitEvent():
            cause = externtal_event.cause if isinstance(externtal_event.cause, str) else None
            return LoopExitEvent(
                cause=cause,
            )
        case models.CompletionEvent():
            return CompletionEvent(
                completion=externtal_event.completion,
                done=externtal_event.done,
                tool_calls=cast_tool_calls(externtal_event.tool_calls),
            )
        case models.CompletionMistakeEvent():
            return CompletionMistakeEvent(
                cause=externtal_event.error,
            )
        case models.CompactionEvent():
            return CompactionEvent(
                message=externtal_event.message,
                result=externtal_event.result,
            )
        case models.ToolErrorEvent():
            return ToolErrorEvent(
                tool_name=externtal_event.tool_name,
                args=cast_tool_args(externtal_event.args),
                cause=externtal_event.cause,
            )

        case models.ProvidedToolCallEvent():
            if not isinstance(externtal_event.result_id, str):
                raise AgentAPIError("agent api has no result id")

            return ProvidedToolCallEvent(
                agent_id=externtal_event.agent_id,
                result_id=externtal_event.result_id,
                session_id=externtal_event.session_id,
                tool=externtal_event.tool,
                args=cast_tool_args(externtal_event.args),
            )
        case models.ToolResultEvent():
            return ToolResultEvent(
                content=cast_content_parts(externtal_event.result),
            )
        case models.Error():
            return ErrorEvent(
                cause=cast_to_str(externtal_event.message),
            )
        case _:
            raise ValueError(f"unknown event type {type(externtal_event).__name__}")


def determine_internal_response(data: str) -> Event | StopStream:
    response = determine_response(data)
    if isinstance(response, StopStream):
        return response
    return cast_to_internal(response)


def prepare_tools(tools: list[Tool]) -> list[models.ProvidedToolServer]:

    allowed_tools = [
        models.ProvidedTool(
            name=t.name(),
            description=t.description(),
            schema=models.ProvidedToolSchema.from_dict(t.schema()),
        )
        for t in tools
    ]

    return [models.ProvidedToolServer(tools=allowed_tools)]


def prepare_content_part(content_parts: list[ContentPart]) -> list[models.ContentPart]:
    return [
        models.ContentPart(
            image_url=cp.image_url if cp.image_url is not NO_IMAGE_URL else "",
            text=cp.text,
        )
        for cp in content_parts
    ]


class AgentAPIChatAdapter(Chat):
    _agent_url: str
    _agent_client: Client

    def __init__(  # noqa: PLR0913 - so strict DI is better than any implicit shit
        self,
        *,
        agent_url: str,
        agent_client: Client,
        session_statement: SessionStatement,
        consolidation_status: ConsolidationStatus,
        interruptor: Interruptor,
        logger: logging.Logger,
    ) -> None:
        super().__init__(session_statement, interruptor, consolidation_status, logger)
        self._agent_url = agent_url
        self._agent_client = agent_client

    def _build_url(self, sesssion_id: SessionID) -> str:
        return "/".join(
            [
                self._agent_url.rstrip("/"),
                "chat",
                sesssion_id,
            ],
        )

    @override
    def _run_chat_stream(
        self,
        *,
        request: ContentPart,
        session_id: SessionID,
        tools: list[Tool],
    ) -> Iterator[Event]:
        """Run the agentic loop with the provided tools _DEFAULT_CHAT_STREAM_TIMEOUT
        All events are processed through the introduced event handler
        """
        chat_body: models.ChatBody = models.ChatBody(
            logging=True,
            user_request=prepare_content_part([request]),
            tool_servers=prepare_tools(tools),
        )

        httpx_client = self._agent_client.get_httpx_client()

        try:
            return self._handle_stream(
                chat_body=chat_body,
                url=self._build_url(session_id),
                httpx_client=httpx_client,
            )
        except httpx2.ConnectError as err:
            raise AgentConnectionError(err) from err
        except Exception as err:
            raise AgentAPIError(f"chat: {err}") from err

    def _handle_stream(
        self,
        *,
        chat_body: models.ChatBody,
        url: str,
        httpx_client: httpx2.Client,
    ) -> Iterator[Event]:
        with httpx_client.stream(
            method="POST",
            url=url,
            json=chat_body.to_dict(),
            timeout=_DEFAULT_CHAT_STREAM_TIMEOUT,
        ) as response:
            if response.status_code != EXPECTED_OK_STAUS_CODE:
                raise UnexpectedStreamStatusCodeError(f"cause: {response.text}")
            for line in response.iter_lines():
                # keepalive strings is empty
                if line == "":
                    continue
                ev = determine_internal_response(line)
                if isinstance(ev, StopStream):
                    return
                yield ev
