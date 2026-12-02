import secrets
import signal
import threading
from typing import TYPE_CHECKING, Protocol

from ardtg.server.endpoints import (
    AttachSessionHandler,
    ContactsHandler,
    HealthHandler,
    WebhookHandler,
)
from ardtg.server.http_server import NiceHTTPServer

if TYPE_CHECKING:
    import logging
    import types

    import telebot

    from ardtg.server.endpoints import Attacher, ContactStorage
    from ardtg.telegram.service import TelegramService


class AppStatusNotifier(Protocol):
    def notify_about_up(self) -> None: ...
    def notify_about_down(self) -> None: ...


class PlaceholderNotifier:
    _logger: logging.Logger

    def __init__(self, logger: logging.Logger) -> None:
        super().__init__()
        self._logger = logger.getChild("PlaceholderNotifier")

    def notify_about_up(self) -> None:
        self._logger.info("server up: no where to notify")

    def notify_about_down(self) -> None:
        self._logger.info("server down: no where to notify")


class BotApp:
    _bot: telebot.TeleBot
    _http_server: NiceHTTPServer
    _logger: logging.Logger
    _notifier: AppStatusNotifier
    _secret_webhook_token: str | None
    _telegram_service: TelegramService
    _webhook_url: str | None

    def __init__(  # noqa: PLR0913
        self,
        *,
        attacher: Attacher,
        contact_storage: ContactStorage,
        telegram_service: TelegramService,
        notifier: AppStatusNotifier | None,
        webhook_url: str | None,
        bot: telebot.TeleBot,
        logger: logging.Logger,
    ) -> None:
        self._logger = logger.getChild("BotApp")
        self._notifier = notifier if notifier is not None else PlaceholderNotifier(logger)
        self._bot = bot
        self._webhook_url = webhook_url
        self._http_server = NiceHTTPServer(logger)
        self._telegram_service = telegram_service

        # routes
        self._http_server.get("/contacts", ContactsHandler(contact_storage, logger))
        self._http_server.get("/health", HealthHandler())
        self._http_server.post("/attach", AttachSessionHandler(attacher, logger))
        if webhook_url is not None:
            webhook_path = f"/bot/{secrets.token_hex(16)}"
            self._secret_webhook_token = secrets.token_hex(32)
            self._http_server.post(
                webhook_path,
                WebhookHandler(bot, self._secret_webhook_token),
            )

    def run(self) -> None:
        self._telegram_service.run()

        notified: bool = False

        def notify_about_down() -> None:
            nonlocal notified
            if notified:
                return
            notified = True
            self._notifier.notify_about_down()

        ## Calls when server is take sigterm
        def _on_terminate(_signum: int, _frame: types.FrameType | None) -> None:
            self._logger.info("got SIGTERM, shutting down")
            notify_about_down()
            raise SystemExit(0)

        _ = signal.signal(signal.SIGTERM, _on_terminate)

        try:
            self._notifier.notify_about_up()

            # Run with only webhook
            if self._webhook_url is not None:
                if self._secret_webhook_token is None:
                    raise ValueError("Secret webhook token must be a not None")

                _ = self._bot.remove_webhook()
                _ = self._bot.set_webhook(
                    url=self._webhook_url,
                    secret_token=self._secret_webhook_token,
                )
                self._logger.info("run with webhook")
                self._http_server.serve_forever()

            # Run with infinity polling
            else:
                self._logger.info("run with polling")

                def polling() -> None:
                    self._bot.infinity_polling(none_stop=True)

                threading.Thread(target=polling, daemon=True).start()
                self._http_server.serve_forever()

        finally:
            notify_about_down()
