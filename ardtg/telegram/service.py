from abc import ABC, abstractmethod

import telebot
import telebot.types as telebot_types

TELEGRAM_GUIDE = """
## Telegram Gateway

You receive user messages from the messenger `Telegram`. Markdown is fully supported.
- All attachments sent by the user are stored in `tmp/*` of your default cwd
- To send anything back, it must also be in your default cwd folder
- The messenger format is not convenient for longreads and articles. Avoid TL;DR
- Use markdown wisely. For simple responses (1-2 sentences) it is superfluous
- If a response does not require additional user context, respond rateably
- If you receive a sticker, you can send a sticker back
- When the conversation seems exhausted you can:
    send a reaction and stay quiet, approve with a sticker and stay quiet,
    or just "ok" or a standalone emoji.
- The user already receives all your output as Telegram messages
"""

ALLOWED_UPDATES_LIST: list[str] = telebot.util.update_types


class TelegramHandler(ABC):
    """Telegram route handler.

    Owns its update route and knows how to register it on a bot. Dependencies are
    passed in a constructor.
    """

    @abstractmethod
    def register_on(self, bot: telebot.TeleBot) -> None:
        pass


# class MessageHandler(BasicHandler, ABC):
#     @abstractmethod
#     def handle(self, message: telebot_types.Message, bot: telebot.TeleBot) -> None:
#         pass
#
#
# class CallBackQueryHandler(BasicHandler, ABC):
#     @abstractmethod
#     def handle(self, call: telebot_types.CallbackQuery, bot: telebot.TeleBot) -> None:
#         pass


class CommandPrompter(ABC):
    @abstractmethod
    def command_prompt(self) -> tuple[str, str]:
        pass


class TelegramService:
    _handlers: list[TelegramHandler]
    _bot: telebot.TeleBot

    def __init__(
        self,
        handlers: list[TelegramHandler],
        bot: telebot.TeleBot,
    ) -> None:
        self._handlers = handlers
        self._bot = bot

    def run(self) -> None:
        """Register routes bot handlers."""
        self.register_command_prompt()
        self.register_handlers()

    def register_command_prompt(self) -> None:
        """Register routes bot handlers."""

        command_prompts: list[telebot_types.BotCommand] = []

        for handler in self._handlers:
            if not isinstance(handler, CommandPrompter):
                continue
            command, description = handler.command_prompt()
            command_prompts.append(
                telebot_types.BotCommand(command, description),
            )

        _ = self._bot.set_my_commands(command_prompts)

    def register_handlers(self) -> None:
        """Register routes bot handlers."""
        for handler in self._handlers:
            handler.register_on(self._bot)
