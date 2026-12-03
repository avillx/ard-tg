from typing import Protocol, override

import telebot  # noqa: TC002 - telebot inspect signature of middlewares and handlers
import telebot.types as telebot_types  # noqa: TC002 - telebot inspect signature of middlewares and handlers

from ardtg.domain.chat import ChatInterruptionError, ChatSuperflousInterruptError
from ardtg.telegram.errors import handle_unexpected_exception
from ardtg.telegram.service import CommandPrompter, MessageHandler

_COMMAND = "interrupt"


class ChatInterruptor(Protocol):
    def interrupt_chat(self) -> None: ...


class InterruptHandler(MessageHandler, CommandPrompter):
    """Handle interrupt of the agent stream

    Expect call from `/interrupt` command
    """

    _interruptor: ChatInterruptor

    def __init__(self, interruptor: ChatInterruptor) -> None:
        self._interruptor = interruptor

    @override
    def command_prompt(self) -> tuple[str, str]:
        return _COMMAND, "🚧 Interrupt agent response"

    @override
    def register_on(self, bot: telebot.TeleBot) -> None:
        bot.register_message_handler(self.handle, commands=[_COMMAND], pass_bot=True)

    @override
    def handle(self, message: telebot_types.Message, bot: telebot.TeleBot) -> None:
        try:
            self._interruptor.interrupt_chat()
        except ChatSuperflousInterruptError:
            _ = bot.send_message(message.chat.id, "⚠️ Chat aleady not running")
            raise
        except ChatInterruptionError as err:
            raise handle_unexpected_exception(
                bot, message.chat.id, "⚠️ Can't interrupt agent running chat", err
            ) from err

        _ = bot.send_message(message.chat.id, "🚧 Interrupting agent")
