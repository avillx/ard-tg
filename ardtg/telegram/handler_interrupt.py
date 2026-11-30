from typing import TYPE_CHECKING, override

from ardtg.domain.interruption import InterruptError
from ardtg.domain.session import NO_SESSION
from ardtg.telegram.service import CommandPrompter, MessageHandler

if TYPE_CHECKING:
    import telebot
    import telebot.types as telebot_types

    from ardtg.domain.interruption import Interruptor
    from ardtg.domain.session import SessionStatement

_COMMAND = "interrupt"


class InterruptHandler(MessageHandler, CommandPrompter):
    """Handle interrupt of the agent stream

    Expect call from `/interrupt` command
    """

    _interruptor: Interruptor
    _session_statement: SessionStatement

    def __init__(self, interruptor: Interruptor, session_statement: SessionStatement):
        self._interruptor = interruptor
        self._session_statement = session_statement

    @override
    def command_prompt(self) -> tuple[str, str]:
        return _COMMAND, "🚧 Interrupt agent response"

    @override
    def register_on(self, bot: telebot.TeleBot) -> None:
        bot.register_message_handler(self.handle, commands=[_COMMAND], pass_bot=True)

    @override
    def handle(self, message: telebot_types.Message, bot: telebot.TeleBot) -> None:
        session_id = self._session_statement.get_session_id()
        if session_id is NO_SESSION:
            _ = bot.send_message(message.chat.id, "⚠️ Session is not set to interrupt")
            return

        try:
            self._interruptor.interrupt(session_id)
        except InterruptError as err:
            _ = bot.send_message(message.chat.id, "⚠️ Agent error: can't interrupt session")
            raise err

        _ = bot.send_message(message.chat.id, "🚧 Interrupting agent")
