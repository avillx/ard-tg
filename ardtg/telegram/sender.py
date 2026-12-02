from typing import TYPE_CHECKING

from telebot.formatting import escape_markdown

if TYPE_CHECKING:
    import telebot


class TelegramMessangeSenderBot:
    _bot: telebot.TeleBot

    def __init__(self, bot: telebot.TeleBot) -> None:
        self._bot = bot

    def send(self, chat_id: int, message: str) -> None:
        _ = self._bot.send_message(
            chat_id=chat_id,
            text=escape_markdown(message),
        )
