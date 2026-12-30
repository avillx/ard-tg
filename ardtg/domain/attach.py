import contextlib
from typing import TYPE_CHECKING, Protocol

from ardtg.domain.contacts import ContactsGetError
from ardtg.domain.error import ARDTGBuisnessLogicError, ARDTGError
from ardtg.domain.session import NO_SESSION, SessionID, SessionSuperfluousSetError

if TYPE_CHECKING:
    import logging


class AttachError(ARDTGError):
    def __init__(self, *causes: str) -> None:
        super().__init__("Attach:", *causes)


class AttachEnsureContactError(AttachError):
    def __init__(self, chat_id: int, exception: Exception) -> None:
        super().__init__(
            f"chat_id: '{chat_id}'",
            "can't ensure contact existence:",
            str(exception),
        )


class AttachIsSuperflousError(AttachError, ARDTGBuisnessLogicError):
    def __init__(self, session_id: str) -> None:
        super().__init__(
            f"session_id: '{session_id}'",
            "already attached session",
        )


class AttachSendMessageError(AttachError):
    def __init__(
        self,
        chat_id: int,
        session_id: str,
        exception: Exception,
    ) -> None:
        super().__init__(
            f"chat_id: '{chat_id}'",
            f"session_id: '{session_id}'",
            "message not sended:",
            str(exception),
        )


class AttachUnknownContactError(AttachError, ARDTGBuisnessLogicError):
    def __init__(self, chat_id: int) -> None:
        super().__init__("contact is unknown:", str(chat_id))


class Sender(Protocol):
    def send(self, chat_id: int, message: str) -> None: ...


class SessionDefiner(Protocol):
    def set_session_id(self, session_id: SessionID, additional_time: float = 0.0) -> None: ...
    def get_current_session_id(self) -> SessionID | NO_SESSION: ...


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
            if not self._contact_checker.is_contact_exist(chat_id):
                raise AttachUnknownContactError(chat_id)
        except ContactsGetError as err:
            raise AttachEnsureContactError(chat_id, err) from err

        # Fast check before run actual session set.
        # It is has some toctou but is not actaul problem
        # one expected error after sending message is superfuous
        # this mean session already setted and user recieve message
        # the logic is work as expected.
        prev_sess = self._session_definer.get_current_session_id()
        if session_id == prev_sess:
            raise AttachIsSuperflousError(session_id)

        try:
            self._sender.send(chat_id, message)
        except Exception as err:
            raise AttachSendMessageError(chat_id, session_id, err) from err

        # this ignored cause nothing to actually raise
        # message already sended. session_id setted
        # superfluous prevents by session definer check before
        with contextlib.suppress(SessionSuperfluousSetError):
            self._session_definer.set_session_id(
                session_id=session_id,
                additional_time=await_time,
            )

        self._logger.info("session %s attached to chat %s", session_id, chat_id)
