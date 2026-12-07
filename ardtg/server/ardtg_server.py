import secrets
from typing import TYPE_CHECKING

from ardtg.server.endpoints import (
    Attacher,
    AttachSessionHandler,
    ContactsHandler,
    ContactStorage,
    HealthHandler,
    WebhookHandler,
)
from ardtg.server.http_server import NiceHTTPServer

if TYPE_CHECKING:
    import logging

    from telebot import TeleBot


class ARDTGHTTPServer:
    _http_server: NiceHTTPServer
    _secret_webhook_token: str | None
    _webhook_url: str | None
    _webhook_path: str | None
    _logger: logging.Logger

    def __init__(
        self,
        webhook_url: str | None,
        logger: logging.Logger,
    ) -> None:
        self._logger = logger.getChild("ARDTGHTTPServer")
        self._http_server = NiceHTTPServer(self._logger)
        self._webhook_url = webhook_url
        self._secret_webhook_token = None
        self._webhook_path = None

    def init_routes(
        self,
        bot: TeleBot,
        contact_storage: ContactStorage,
        attacher: Attacher,
    ) -> None:
        if self._webhook_url is not None:
            self._secret_webhook_token = secrets.token_hex(32)
            self._webhook_path = f"/bot/{secrets.token_hex(16)}"
            self._http_server.post(
                self._webhook_path,
                WebhookHandler(bot, self._secret_webhook_token),
            )
        self._http_server.get("/contacts", ContactsHandler(contact_storage, self._logger))
        self._http_server.get("/health", HealthHandler(), log=False)
        self._http_server.post("/attach", AttachSessionHandler(attacher, self._logger))

    def get_secret_webhook_token(self) -> str | None:
        return self._secret_webhook_token

    def get_webhook_full_url(self) -> str | None:
        if self._webhook_url is None or self._webhook_path is None:
            return None

        return self._webhook_url + self._webhook_path

    def serve_forever(self) -> None:
        self._http_server.serve_forever()
