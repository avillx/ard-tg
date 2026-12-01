from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import logging

    import telebot


class StatusTelegramNotifier:
    _bot: telebot.TeleBot
    _notify_chat_id: int
    _logger: logging.Logger

    def __init__(
        self,
        bot: telebot.TeleBot,
        notify_chat_id: int,
        logger: logging.Logger,
    ) -> None:
        super().__init__()
        self._bot = bot
        self._notify_chat_id = notify_chat_id
        self._logger = logger.getChild("MessageStatusNotifier")

    def _notify(self, text: str) -> None:
        """Send a notification message with the given text to the selected chat."""
        try:
            _ = self._bot.send_message(
                chat_id=self._notify_chat_id,
                text=text,
            )
        except Exception as err:  # noqa: BLE001 - telebot has no error types
            self._logger.error("failed notify about app up: %s", err)

    def notify_about_up(self) -> None:
        self._notify("🔹 Ready")

    def notify_about_down(self) -> None:
        self._notify("🔻 Down")
