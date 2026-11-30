from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Protocol, override

from ardtg.domain.sender import SendError
from ardtg.domain.session import SessionID, SuperfluousSetSessionError

if TYPE_CHECKING:
    import logging

    from ardtg.domain.sender import Sender


class SessionDefiner(Protocol):
    def set_session_id(self, session_id: SessionID, additional_time: float = 0.0) -> None:
        ...


class Attacher(ABC):
    @abstractmethod
    def attach(self, session_id: SessionID, chat_id: int, message: str, await_time: float) -> None:
        pass

class AttachError(Exception):
    pass


class AttachService(Attacher):
    """Serve attaching an agent session to a chat from an external invocation

    e.g. an agent wants to initiate contact with the user from autonomous mode
    """

    _session_definer: SessionDefiner
    _sender: Sender
    _logger: logging.Logger

    def __init__(
        self,
        session_definer: SessionDefiner,
        sender: Sender,
        logger: logging.Logger,
    ):
        self._session_definer = session_definer
        self._logger = logger.getChild("Attach")
        self._sender = sender

    @override
    def attach(self, session_id: SessionID, chat_id: int, message: str, await_time: float) -> None:
        try:
            self._session_definer.set_session_id(session_id=session_id, additional_time=await_time)
        except SuperfluousSetSessionError as err:
            raise AttachError("Session attach is superfluous. Messages already received") from err

        try:
            self._sender.send(chat_id, message)
        except SendError as err:
            self._logger.error(
                "send attachment message is failed. session: %s. chat: %s. error: %s",
                session_id,
                chat_id,
                err,
            )
            raise AttachError("gateway has problem. message is not sended") from err

        self._logger.info("session %s attached to chat %s", session_id, chat_id)
