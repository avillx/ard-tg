import threading
import time
from typing import TYPE_CHECKING, Protocol

from ardtg.domain.error import ARDTGBuisnessLogicError, ARDTGError
from ardtg.domain.profile import DEFAULT_PROFILE, DEFAULT_PROFILE_STRING_NAME, ProfileName

if TYPE_CHECKING:
    import logging


DEFAULT_SESSION_TTL: float = 600
NO_SESSION = sentinel("NO_SESSION")

SessionID = str


class SessionError(ARDTGError):
    def __init__(self, *causes: str) -> None:
        super().__init__("Session:", *causes)


class SessionSuperfluousDropError(SessionError, ARDTGBuisnessLogicError):
    def __init__(self) -> None:
        super().__init__("can't drop session already is not setted")


class SessionSuperfluousSetError(SessionError, ARDTGBuisnessLogicError):
    def __init__(self, session_id: SessionID) -> None:
        super().__init__("session already is actual.", f"session_id {session_id}")


class SessionCreationError(SessionError):
    def __init__(self, exception: Exception) -> None:
        super().__init__("can't create a new session.", str(exception))


class SessionInterruptionOnDropError(SessionError):
    def __init__(self, session_id: SessionID, exception: Exception) -> None:
        super().__init__(
            "can't interrupt session before drop it.", f"session_id: {session_id}", str(exception)
        )


class SessionCreator(Protocol):
    def new_session(self, profile_name: ProfileName | DEFAULT_PROFILE, instruction: str) -> str: ...


class ProfileStatement(Protocol):
    def get_selected_profile(self) -> ProfileName | DEFAULT_PROFILE: ...


class Interruptor(Protocol):
    def interrupt(self, session_id: SessionID) -> None: ...


class TimeProvider(Protocol):
    def now(self) -> float: ...


class SystemTime:
    def now(self) -> float:
        return time.monotonic()


class SessionService:
    """Service with session management responsibility."""

    _profile_name: ProfileName | DEFAULT_PROFILE
    _profile_statement: ProfileStatement
    _session_creator: SessionCreator
    _interruptor: Interruptor
    _actual_session: SessionID | NO_SESSION
    _last_update: float
    _life_time: float
    _instruction: str
    _logger: logging.Logger
    _mutex: threading.Lock = threading.Lock()
    _additional_time: float
    _time: TimeProvider

    def __init__(  # noqa: PLR0913
        self,
        *,
        profile_statement: ProfileStatement,
        life_time: float,
        instruction: str,
        logger: logging.Logger,
        session_creator: SessionCreator,
        interruptor: Interruptor,
        time: TimeProvider | None = None,
    ) -> None:
        self._logger = logger.getChild("Sessions")
        self._session_creator = session_creator
        self._interruptor = interruptor
        self._life_time = life_time
        self._last_update = 0.0
        self._actual_session = NO_SESSION
        self._mutex = threading.Lock()
        self._instruction = instruction
        self._additional_time = 0.0
        self._time = SystemTime() if time is None else time

        self._profile_name = profile_statement.get_selected_profile()
        self._profile_statement = profile_statement

    def drop_session(self) -> None:
        """Drop the current session and set it to None."""
        self._logger.info("drop session requested")
        with self._mutex:
            if self._actual_session == NO_SESSION:
                raise SessionSuperfluousDropError
            actual_sess = self._actual_session

            try:
                self._interruptor.interrupt(actual_sess)
            except Exception as err:
                raise SessionInterruptionOnDropError(actual_sess, err) from err

            self._actual_session = NO_SESSION
            self._additional_time = 0.0
            self._logger.info("session: '%s' droped", actual_sess)

    def set_session_id(self, session_id: SessionID, additional_time: float = 0.0) -> None:
        """Set the session id as the actual session

        additional_time extends the time to live of the set session
        """
        with self._mutex:
            if session_id == self._actual_session and not self._is_session_expires():
                raise SessionSuperfluousSetError(session_id)

            self._additional_time = additional_time
            self._last_update = self._time.now()
            self._actual_session = session_id

    def get_current_session_id(self) -> SessionID | NO_SESSION:
        """Get the current session has no side effects."""
        with self._mutex:
            return self._actual_session

    def get_unexpired_session_id(self) -> SessionID:
        """Get the session, creating a new one when it is unset or expired."""
        with self._mutex:
            selected_profile = self._profile_statement.get_selected_profile()

            if (
                self._actual_session is NO_SESSION
                or self._is_session_expires()
                or self._profile_name != selected_profile
            ):
                self._actual_session = self._new_session()

            self._last_update = self._time.now()
            self._additional_time = 0.0
            return self._actual_session

    def _is_session_expires(self) -> bool:
        now = self._time.now()
        idle_time = now - self._last_update
        return idle_time > (self._life_time + self._additional_time)

    def _new_session(self) -> SessionID:
        self._logger.info("new session requested")
        self._profile_name = self._profile_statement.get_selected_profile()
        if self._profile_name is DEFAULT_PROFILE:
            self._profile_name = DEFAULT_PROFILE_STRING_NAME
        try:
            session_id = self._session_creator.new_session(
                instruction=self._instruction,
                profile_name=self._profile_name,
            )

        except Exception as err:
            raise SessionCreationError(err) from err

        self._logger.info("created new session with id: %s", session_id)
        return session_id
