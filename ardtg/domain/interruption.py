from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ardtg.domain.session import SessionID


class InterruptError(Exception):
    pass


class Interruptor(ABC):
    @abstractmethod
    def interrupt(self, session_id: SessionID) -> None:
        pass
