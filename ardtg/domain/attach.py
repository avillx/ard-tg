from typing import TYPE_CHECKING, Protocol

from ardtg.domain.contacts import ContactsGetError
from ardtg.domain.session import SessionID, SessionSuperfluousSetError

if TYPE_CHECKING:
    import logging


class AttachEnsureContactError(Exception):
    pass


class AttachIsSuperflousError(Exception):
    pass


class AttachSendMessageError(Exception):
    pass


class AttachUnknownContactError(Exception):
    pass


class Sender(Protocol):
    def send(self, chat_id: int, message: str) -> None: ...


class SessionDefiner(Protocol):
    def set_session_id(self, session_id: SessionID, additional_time: float = 0.0) -> None: ...


class ContactChecker(Protocol):
    def is_contact_exist(self, chat_id: int) -> bool: ...


class AttachService:
    """Serve attaching an agent session to a chat from an external invocation

    e.g. an agent wants to initiate contact with the user from autonomous mode
    """

    _session_definer: SessionDefiner
    _contact_checker: ContactChecker
    _sender: Sender
    _logger: logging.Logger

    def __init__(
        self,
        session_definer: SessionDefiner,
        contact_checker: ContactChecker,
        sender: Sender,
        logger: logging.Logger,
    ) -> None:
        self._session_definer = session_definer
        self._contact_checker = contact_checker
        self._sender = sender
        self._logger = logger.getChild("Attach")

    def attach(self, session_id: SessionID, chat_id: int, message: str, await_time: float) -> None:
        """Attach provided session id as agent gateway session.

        Raises:
            AttachSessionError: If session already attached
            AttachSendMessageError: If session attached but user not recieve message.
        """
        try:
            if self._contact_checker.is_contact_exist(chat_id):
                raise AttachUnknownContactError(f"can't attach unknown contact: {chat_id}")
        except ContactsGetError as err:
            raise AttachEnsureContactError(
                f"contact checker error, can't ensure contact chat_id: {chat_id}. {err}",
            ) from err

        try:
            self._session_definer.set_session_id(
                session_id=session_id,
                additional_time=await_time,
            )
        except SessionSuperfluousSetError as err:
            self._logger.error(
                "attach already attached session. session_id: %s. for chat_id: %s",
                session_id,
                chat_id,
            )
            raise AttachIsSuperflousError(
                f"Session attach is superfluous. Messages already received: {err}",
            ) from err

        try:
            self._sender.send(chat_id, message)
        except Exception as err:
            self._logger.error(
                "send attachment message is failed. session: %s. chat: %s. error: %s",
                session_id,
                chat_id,
                err,
            )
            raise AttachSendMessageError(
                f"gateway has problem. message is not sended: {err}",
            ) from err

        self._logger.info("session %s attached to chat %s", session_id, chat_id)
