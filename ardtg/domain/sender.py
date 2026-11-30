from abc import ABC, abstractmethod


class SendError(Exception):
    pass


class Sender(ABC):
    @abstractmethod
    def send(self, chat_id: int, message: str):
        pass
