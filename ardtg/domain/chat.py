import threading
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Protocol

from ardtg.domain.error import ARDTGBuisnessLogicError, ARDTGError
from ardtg.domain.session import NO_SESSION

if TYPE_CHECKING:
    import logging
    from collections.abc import Iterator

    from ardtg.domain.interruption import Interruptor
    from ardtg.domain.session import SessionID

ToolArgs = dict[str, Any]  # pyright: ignore[reportExplicitAny]
ResultID = str
ToolSchema = dict[str, Any]  # pyright: ignore[reportExplicitAny]
NO_IMAGE_URL = sentinel("NO_IMAGE_URL")


class ChatError(ARDTGError):
    def __init__(self, *causes: str) -> None:
        super().__init__("Chat:", *causes)


class ChatHandlerError(ChatError):
    def __init__(self, event: Event, exception: Exception) -> None:
        super().__init__(
            "process event failed", f"event: {event.__class__.__name__}", str(exception)
        )


class ChatUnexpectedEventError(ChatError):
    def __init__(self, event: Event) -> None:
        super().__init__("can't process unexpected event.", f"event: {event.__class__.__name__}")


class ChatStreamError(ChatError):
    def __init__(self, exception: Exception) -> None:
        super().__init__("event stream failed.", str(exception))


class ChatInterruptionError(ChatError):
    def __init__(self, exception: Exception) -> None:
        super().__init__("can't interrupt session.", str(exception))


class ChatGetSessionError(ChatError):
    def __init__(self, exception: Exception) -> None:
        super().__init__("can't get session.", str(exception))


class ChatSuperflousInterruptError(ChatError, ARDTGBuisnessLogicError):
    def __init__(self) -> None:
        super().__init__("chat already is not running")


class ChatCantInterruptOnHandlerProblemError(ChatError):
    def __init__(self, interrupt_exception: Exception, handler_exception: Exception) -> None:
        super().__init__(
            "get handler exception. attempt to interrupt chat and then get interruption exception",
            str(interrupt_exception),
            str(handler_exception),
        )


class ChatRunningConsolidationError(ChatError, ARDTGBuisnessLogicError):
    def __init__(self) -> None:
        super().__init__("consolidation is running")


@dataclass(frozen=True, slots=True)
class ToolResult:
    result_id: ResultID
    content: list[ContentPart]


class Tool(ABC):
    _name: str
    _desctiption: str
    _schema: ToolSchema

    def __init__(self, name: str, description: str, schema: ToolSchema) -> None:
        self._name = name
        self._desctiption = description
        self._schema = schema

    def name(self) -> str:
        return self._name

    def description(self) -> str:
        return self._desctiption

    def schema(self) -> ToolSchema:
        return self._schema

    @abstractmethod
    def execute(self, args: ToolArgs) -> str:
        pass


@dataclass(frozen=True, slots=True)
class ContentPart:
    image_url: str | NO_IMAGE_URL
    text: str


@dataclass(frozen=True, slots=True)
class ToolCall:
    tool: str
    args: ToolArgs


@dataclass(frozen=True, slots=True)
class Event:
    pass


@dataclass(frozen=True, slots=True)
class LoopExitEvent(Event):
    cause: str | None


@dataclass(frozen=True, slots=True)
class CompletionEvent(Event):
    done: bool
    completion: str
    tool_calls: list[ToolCall]


@dataclass(frozen=True, slots=True)
class CompletionMistakeEvent(Event):
    cause: str


@dataclass(frozen=True, slots=True)
class CompactionEvent(Event):
    message: str
    result: str


@dataclass(frozen=True, slots=True)
class ToolErrorEvent(Event):
    cause: str
    tool_name: str
    args: ToolArgs


@dataclass(frozen=True, slots=True)
class ProvidedToolCallEvent(Event):
    tool: str
    agent_id: str
    session_id: str
    result_id: ResultID
    args: ToolArgs


@dataclass(frozen=True, slots=True)
class ErrorEvent(Event):
    cause: str


@dataclass(frozen=True, slots=True)
class ToolResultEvent(Event):
    content: list[ContentPart]


class EventHandler(ABC):
    @abstractmethod
    def process_loop_exit(self, event: LoopExitEvent) -> None: ...

    @abstractmethod
    def process_compaction(self, event: CompactionEvent) -> None: ...

    @abstractmethod
    def process_completion(self, event: CompletionEvent) -> None: ...

    @abstractmethod
    def process_completion_mistake(self, event: CompletionMistakeEvent) -> None: ...

    @abstractmethod
    def process_tool_error(self, event: ToolErrorEvent) -> None: ...

    @abstractmethod
    def process_tool_result(self, event: ToolResultEvent) -> None: ...

    @abstractmethod
    def process_error(self, err: ErrorEvent) -> None: ...

    @abstractmethod
    def process_provided_toolcall(self, event: ProvidedToolCallEvent) -> None: ...


class SessionStatement(Protocol):
    def get_unexpired_session_id(self) -> SessionID: ...


class ConsolidationStatus(Protocol):
    def is_running(self) -> bool: ...


class Chat(ABC):
    _session_statement: SessionStatement
    _interruptor: Interruptor
    _logger: logging.Logger
    _consolidation_status: ConsolidationStatus

    _running_session: SessionID | NO_SESSION
    _running_session_mutex: threading.Lock = threading.Lock()

    def __init__(
        self,
        session_statement: SessionStatement,
        interruptor: Interruptor,
        consolidation_status: ConsolidationStatus,
        logger: logging.Logger,
    ) -> None:
        self._logger = logger.getChild("Chat")
        self._session_statement = session_statement
        self._interruptor = interruptor
        self._consolidation_status = consolidation_status
        self._running_session = NO_SESSION

    def is_chat_running(self) -> bool:
        with self._running_session_mutex:
            return self._running_session is not NO_SESSION

    def interrupt_chat(self) -> None:
        """Interrupt running chat.

        Raises:
            ChatSuperflousInterruptError
            ChatError - on failed interruption
        """
        with self._running_session_mutex:
            if self._running_session == NO_SESSION:
                raise ChatSuperflousInterruptError
            self._interrupt_chat(self._running_session)
            self._logger.info("interrupt running chat. session_id %s", self._running_session)

    def _interrupt_chat(self, session_id: SessionID) -> None:
        try:
            self._interruptor.interrupt(session_id)
        except Exception as err:
            raise ChatInterruptionError(err) from err

    def chat(
        self,
        request: ContentPart,
        event_handler: EventHandler,
        provided_tools: list[Tool],
    ) -> None:
        """Run the agentic loop with the provided tools _DEFAULT_CHAT_STREAM_TIMEOUT
        All events are processed through the introduced event handler

        Raises:
            ChatRunningConsolidationError: when consolidation running
            ChatGetSessionError: when can't get session error
            StreamError: when can't produce stream
            HandlerError: when handler failed event handling
            ChatCantInterruptOnHandlerProblemError: when recieve handler error and can't interrupt
              the chat

        Returns:
            None
        """
        if self._consolidation_status.is_running():
            raise ChatRunningConsolidationError

        with self._running_session_mutex:
            session_id = self._get_session()
            self._running_session = session_id

        self._logger.info("chat started with session: %s", session_id)

        try:
            stream = self._get_chat_stream(request, session_id, provided_tools)
            self._run_chat_stream_event_handling(event_handler, session_id, stream)
        finally:
            with self._running_session_mutex:
                self._running_session = NO_SESSION

    def _get_session(self) -> SessionID:
        if self._running_session is not NO_SESSION:
            self._interruptor.interrupt(self._running_session)
        try:
            return self._session_statement.get_unexpired_session_id()
        except Exception as err:
            self._logger.error("actual session no recieved. cause: %s", err)
            raise ChatGetSessionError(err) from err

    @abstractmethod
    def _run_chat_stream(
        self,
        *,
        request: ContentPart,
        session_id: SessionID,
        tools: list[Tool],
    ) -> Iterator[Event]:
        pass

    def _get_chat_stream(
        self,
        request: ContentPart,
        session_id: SessionID,
        provided_tools: list[Tool],
    ) -> Iterator[Event]:
        try:
            return self._run_chat_stream(
                request=request,
                session_id=session_id,
                tools=provided_tools,
            )
        except Exception as err:
            self._logger.error("stream error %s", err)
            raise ChatStreamError(err) from err

    def _run_chat_stream_event_handling(
        self,
        event_handler: EventHandler,
        session_id: SessionID,
        event_stream: Iterator[Event],
    ) -> None:
        for ev in event_stream:
            try:
                self._handle_event_with_error_wrap(event_handler, ev)
            except ChatHandlerError as err:
                self._interrupt_on_handler_error(session_id, err)
                raise

    def _interrupt_on_handler_error(
        self, session_id: SessionID, handler_err: ChatHandlerError
    ) -> None:
        try:
            self._interrupt_chat(session_id)
        except ChatInterruptionError as interrupt_err:
            raise ChatCantInterruptOnHandlerProblemError(
                interrupt_err, handler_err
            ) from interrupt_err

    def _handle_event_with_error_wrap(self, handler: EventHandler, event: Event) -> None:
        try:
            self._handle_event(handler, event)
        except Exception as err:
            raise ChatHandlerError(event, err) from err

    def _handle_event(self, handler: EventHandler, event: Event) -> None:
        match event:
            case ProvidedToolCallEvent():
                handler.process_provided_toolcall(event)

            case CompactionEvent():
                handler.process_compaction(event)

            case CompletionEvent():
                handler.process_completion(event)

            case CompletionMistakeEvent():
                handler.process_completion_mistake(event)

            case LoopExitEvent():
                handler.process_loop_exit(event)

            case ToolResultEvent():
                handler.process_tool_result(event)

            case ToolErrorEvent():
                handler.process_tool_error(event)

            case ErrorEvent():
                handler.process_error(event)

            case _:
                raise ChatUnexpectedEventError(event)
