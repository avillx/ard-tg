from typing import TYPE_CHECKING, override

from telebot.formatting import escape_markdown

from ardtg.domain.sender import Sender, SendError

if TYPE_CHECKING:
    import telebot


class TelegramMessangeSenderBot(Sender):
    _bot: telebot.TeleBot

    def __init__(self, bot: telebot.TeleBot) -> None:
        super().__init__()
        self._bot = bot

    @override
    def send(self, chat_id: int, message: str):
        try:
            _ = self._bot.send_message(
                chat_id=chat_id,
                text=escape_markdown(message),
            )
        except Exception as err:
            raise SendError() from err
