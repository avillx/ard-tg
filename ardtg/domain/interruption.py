from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import logging

    from ardtg.domain.session import SessionID


class InterruptError(Exception):
    pass


class Interruptor(ABC):
    _logger: logging.Logger

    def __init__(self, logger: logging.Logger) -> None:
        super().__init__()
        self._logger = logger.getChild("Interruptor")

    @abstractmethod
    def _call_interruption(self, session_id: SessionID) -> None:
        pass

    def interrupt(self, session_id: SessionID) -> None:
        """Interrupt the agent session in progress."""
        self._logger.info("interrupting, session: %s", session_id)

        try:
            self._call_interruption(session_id)
        except Exception as err:
            self._logger.error(
                "session %s is not interrupted. cause %s",
                session_id,
                err,
            )
            raise InterruptError(f"interruption failed: {err}") from err
