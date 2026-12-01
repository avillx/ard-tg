from typing import TYPE_CHECKING, override

from telebot.formatting import escape_markdown

from ardtg.domain.sender import Sender

if TYPE_CHECKING:
    import logging

    import telebot


class TelegramMessangeSenderBot(Sender):
    _bot: telebot.TeleBot

    def __init__(self, bot: telebot.TeleBot,logger: logging.Logger) -> None:
        super().__init__(logger)
        self._bot = bot

    @override
    def _send(self, chat_id: int, message: str):
        _ = self._bot.send_message(
            chat_id=chat_id,
            text=escape_markdown(message),
        )
