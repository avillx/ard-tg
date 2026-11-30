from typing import TYPE_CHECKING, Protocol, override

from ardtg.domain.session import NO_SESSION, SessionCreationError, SessionStatement
from ardtg.telegram.service import CommandPrompter, MessageHandler

if TYPE_CHECKING:
    import telebot
    import telebot.types as telebot_types

    from ardtg.domain.interruption import Interruptor
    from ardtg.domain.session import SessionStatement

_COMMAND = "new"


class SessionDropper(Protocol):
    def drop_session(self) -> None: ...


class NewSessionHandler(MessageHandler, CommandPrompter):
    """Handle interrupt of the current session and drop it

    Expect call from `/new` command
    """

    _interruptor: Interruptor
    _session_dropper: SessionDropper
    _session_statement: SessionStatement

    def __init__(
        self,
        interruptor: Interruptor,
        session_dropper: SessionDropper,
        session_statement: SessionStatement,
    ):
        self._interruptor = interruptor
        self._session_dropper = session_dropper
        self._session_statement = session_statement

    @override
    def command_prompt(self) -> tuple[str, str]:
        return _COMMAND, "💠 New session"

    @override
    def register_on(self, bot: telebot.TeleBot) -> None:
        bot.register_message_handler(self.handle, commands=[_COMMAND], pass_bot=True)

    @override
    def handle(self, message: telebot_types.Message, bot: telebot.TeleBot) -> None:

        session_id = self._session_statement.get_session_id()
        if session_id is not NO_SESSION:
            try:
                self._interruptor.interrupt(session_id)
            except SessionCreationError as err:
                msg = "⚠️ Agent error: can't interrupt previus session\n"
                msg += "  new session is not created"
                _ = bot.send_message(message.chat.id, msg)
                raise err

        self._session_dropper.drop_session()
        _ = bot.send_message(message.chat.id, "💠 Session cleaned")
