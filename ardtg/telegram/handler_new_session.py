from typing import TYPE_CHECKING, Protocol, override

import telebot  # noqa: TC002 - telebot inspect signature of middlewares and handlers
import telebot.types as telebot_types  # noqa: TC002 - telebot inspect signature of middlewares and handlers

from ardtg.domain.session import SessionInterruptionOnDropError, SessionSuperfluousDropError
from ardtg.telegram.errors import handle_unexpected_exception
from ardtg.telegram.service import CommandPrompter, MessageHandler

if TYPE_CHECKING:
    from ardtg.domain.interruption import Interruptor

_COMMAND = "new"


class SessionDropper(Protocol):
    def drop_session(self) -> None: ...


class NewSessionHandler(MessageHandler, CommandPrompter):
    """Handle interrupt of the current session and drop it

    Expect call from `/new` command
    """

    _interruptor: Interruptor
    _session_dropper: SessionDropper

    def __init__(
        self,
        interruptor: Interruptor,
        session_dropper: SessionDropper,
    ) -> None:
        self._interruptor = interruptor
        self._session_dropper = session_dropper

    @override
    def command_prompt(self) -> tuple[str, str]:
        return _COMMAND, "💠 New session"

    @override
    def register_on(self, bot: telebot.TeleBot) -> None:
        bot.register_message_handler(self.handle, commands=[_COMMAND], pass_bot=True)

    @override
    def handle(self, message: telebot_types.Message, bot: telebot.TeleBot) -> None:

        try:
            self._session_dropper.drop_session()
        except SessionSuperfluousDropError:
            _ = bot.send_message(message.chat.id, "💠 Session aleady clean")
            raise
        except SessionInterruptionOnDropError as err:
            raise handle_unexpected_exception(
                bot,
                message.chat.id,
                "⚠️ Can't interrupt previus session. Session is not cleaned",
                err,
            ) from err

        _ = bot.send_message(message.chat.id, "💠 Session cleaned")
