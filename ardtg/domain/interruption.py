from abc import ABC, abstractmethod


class InterruptError(Exception):
    pass

class Interruptor(ABC):
    @abstractmethod
    def interrupt(self, session_id: str) -> None:
        pass
