import threading
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Protocol

from ardtg.domain.chat import CompletionEvent, ErrorEvent, Event
from ardtg.domain.error import ARDTGBuisnessLogicError, ARDTGError

if TYPE_CHECKING:
    import logging
    from collections.abc import Iterator


class ConsolidationError(ARDTGError):
    def __init__(self, *causes: str) -> None:
        super().__init__("Chat:", *causes)


class ConsolidationHandlerError(ConsolidationError):
    def __init__(self, event: Event, exception: Exception) -> None:
        super().__init__(
            "process event failed", f"event: {event.__class__.__name__}", str(exception)
        )


class ConsolidationUnexpectedEventError(ConsolidationError):
    def __init__(self, event: Event) -> None:
        super().__init__("can't process unexpected event.", f"event: {event.__class__.__name__}")


class ConsolidationStreamError(ConsolidationError):
    def __init__(self, exception: Exception) -> None:
        super().__init__("event stream failed.", str(exception))


class ConsolidationRunningChatError(ConsolidationError, ARDTGBuisnessLogicError):
    def __init__(self) -> None:
        super().__init__("chat is running")


class ConsolidationAlreadyRunningError(ConsolidationError, ARDTGBuisnessLogicError):
    def __init__(self) -> None:
        super().__init__("consolidation already running")


class ConsolidationEventHandler(ABC):
    @abstractmethod
    def process_completion(self, event: CompletionEvent) -> None:
        pass

    @abstractmethod
    def process_error(self, err: ErrorEvent) -> None:
        pass


class ChatStatus(Protocol):
    def is_chat_running(self) -> bool: ...


class ConsolidatorStatus:
    """ConsolidatorStatus is a glue code for avoid cycle deps.

    Is provide ConsolidationStatus protocol for chat.
    """

    _consolidator: Consolidator | None

    def __init__(self) -> None:
        self._consolidator = None

    def is_running(self) -> bool:
        if self._consolidator is None:
            raise ConsolidationError(
                "can't check consolidation status, consolidator is not provided"
            )
        return self._consolidator.is_consolidation_running()

    def set_consolidator(self, consolidator: Consolidator) -> None:
        self._consolidator = consolidator


class Consolidator(ABC):
    _chat_status: ChatStatus
    _is_running: bool
    _is_running_mutex: threading.Lock = threading.Lock()
    _logger: logging.Logger

    def __init__(
        self,
        chat_status: ChatStatus,
        logger: logging.Logger,
    ) -> None:
        self._chat_status = chat_status
        self._logger = logger.getChild("Consolidation")
        self._is_running = False

    def is_consolidation_running(self) -> bool:
        with self._is_running_mutex:
            return self._is_running

    @abstractmethod
    def _run_consolidation(self) -> Iterator[Event]:
        pass

    def consolidate(self, handler: ConsolidationEventHandler) -> None:
        """Runs a memeory consolidation for agent

        Raise:
            ConsolidationHandlerError
            ConsolidationStreamError
            ConsolidationRunningChatError
            ConsolidationAlreadyRunningError
        """
        self._logger.info("consolidation requested")

        with self._is_running_mutex:
            if self._is_running:
                raise ConsolidationAlreadyRunningError
            self._is_running = True

        try:
            self._mutex_unsafe_consolidation(handler)
        finally:
            with self._is_running_mutex:
                self._is_running = False

    def _mutex_unsafe_consolidation(self, handler: ConsolidationEventHandler) -> None:
        if self._chat_status.is_chat_running():
            raise ConsolidationRunningChatError

        try:
            stream = self._run_consolidation()
        except Exception as err:
            raise ConsolidationStreamError(err) from err

        for ev in stream:
            try:
                self._process_event(handler, ev)
            except Exception as err:
                raise ConsolidationHandlerError(ev, err) from err

    def _process_event(self, handler: ConsolidationEventHandler, event: Event) -> None:
        match event:
            case CompletionEvent():
                handler.process_completion(event)

            case ErrorEvent():
                handler.process_error(event)

            case _:
                raise ConsolidationUnexpectedEventError(event)
