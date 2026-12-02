import threading
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Protocol

from ardtg.domain.chat import CompletionEvent, ErrorEvent, Event
from ardtg.domain.error import GatewayError

if TYPE_CHECKING:
    import logging
    from collections.abc import Iterator


class ConsolidationHandlerError(Exception):
    pass


class ConsolidationUnexpectedEventError(Exception):
    pass


class ConsolidationStreamError(Exception):
    pass


class ConsolidationRunningChatError(Exception):
    pass


class ConsolidationAlreadyRunningError(Exception):
    pass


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
            raise GatewayError("can't check consolidation status, consolidator is not provided")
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
            self._logger.error("consolidation event stream failed: %s", err)
            raise ConsolidationStreamError from err

        for ev in stream:
            try:
                self._process_event(handler, ev)
            except Exception as err:
                self._logger.error("consolidation event processing failed: %s", err)
                raise ConsolidationHandlerError from err

    def _process_event(self, handler: ConsolidationEventHandler, event: Event) -> None:
        match event:
            case CompletionEvent():
                handler.process_completion(event)

            case ErrorEvent():
                handler.process_error(event)

            case _:
                raise ConsolidationUnexpectedEventError(f"unexpected event: {type(event)}")
