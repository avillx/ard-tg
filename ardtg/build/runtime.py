import signal
import threading
from typing import TYPE_CHECKING, Protocol

from ardtg.domain.error import ARDTGError
from ardtg.storage.filestorage import FileStorage, create_readme_in_storage
from ardtg.telegram.service import ALLOWED_UPDATES_LIST

if TYPE_CHECKING:
    import logging
    import types

    import telebot

    from ardtg.server.ardtg_server import ARDTGHTTPServer
    from ardtg.telegram.service import TelegramService


class AppRuntimeError(ARDTGError):
    def __init__(self, *causes: str) -> None:
        super().__init__("Runtime error:", *causes)


class AppRuntimeServeError(AppRuntimeError):
    def __init__(self, exception: Exception) -> None:
        super().__init__("serve failed.", str(exception))


class AppRuntimeStartError(AppRuntimeError):
    def __init__(self, exception: Exception) -> None:
        super().__init__("start failed.", str(exception))


class AppRuntimeNoneWebhookTokenError(ValueError):
    def __init__(self) -> None:
        super().__init__("Secret webhook token must be a not None")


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


class AppRuntimeShutDown:
    _is_notified: bool
    _notifier: AppStatusNotifier
    _logger: logging.Logger

    def __init__(self, notifier: AppStatusNotifier, logger: logging.Logger) -> None:
        self._is_notified = False
        self._notifier = notifier
        self._logger = logger.getChild("Shutdown")

    def notify_about_down(self) -> None:
        if self._is_notified:
            return
        self._is_notified = True
        self._notifier.notify_about_down()

    def _on_terminate(self, _signum: int, _frame: types.FrameType | None) -> None:
        self._logger.info("got SIGTERM, shutting down")
        self.notify_about_down()
        raise SystemExit(0)

    def register(self) -> None:
        ## Calls _on_terminate when server is take sigterm
        _ = signal.signal(signal.SIGTERM, self._on_terminate)


class AppRuntime:
    _bot: telebot.TeleBot
    _logger: logging.Logger
    _notifier: AppStatusNotifier
    _telegram_service: TelegramService
    _shut_down: AppRuntimeShutDown
    _ardtg_repos_folder: FileStorage
    _ardtg_server: ARDTGHTTPServer

    def __init__(  # noqa: PLR0913
        self,
        *,
        server: ARDTGHTTPServer,
        telegram_service: TelegramService,
        ardtg_repos_folder: FileStorage,
        notifier: AppStatusNotifier,
        bot: telebot.TeleBot,
        logger: logging.Logger,
    ) -> None:
        self._logger = logger.getChild("AppRuntime")
        self._notifier = notifier
        self._bot = bot
        self._telegram_service = telegram_service
        self._ardtg_repos_folder = ardtg_repos_folder
        self._ardtg_server = server
        self._shut_down = AppRuntimeShutDown(
            notifier=self._notifier,
            logger=logger,
        )

    def run(self) -> None:
        try:
            create_readme_in_storage(self._ardtg_repos_folder)
            self._shut_down.register()
            self._telegram_service.run()
            _ = self._bot.remove_webhook()

            run = self._run_with_polling
            if self._ardtg_server.get_webhook_full_url() is not None:
                self._set_webhook()
                run = self._run_with_webhook

        except Exception as err:
            raise AppRuntimeStartError(err) from err

        try:
            self._notifier.notify_about_up()
            run()
        except Exception as err:
            raise AppRuntimeServeError(err) from err
        finally:
            self._shut_down.notify_about_down()

    def _run_with_webhook(self) -> None:
        """Run app http server and telegram bot with webhook.

        Raises:
            AppRuntimeNoneWebhookTokenError
        """
        self._logger.info("run with webhook")

        try:
            self._ardtg_server.serve_forever()
        finally:
            _ = self._bot.remove_webhook()

    def _run_with_polling(self) -> None:
        """Run app http server and telegram bot with polling."""
        self._logger.info("run with polling")

        def polling() -> None:
            self._bot.infinity_polling(allowed_updates=ALLOWED_UPDATES_LIST, none_stop=True)

        threading.Thread(target=polling, daemon=True).start()
        self._ardtg_server.serve_forever()

    def _set_webhook(self) -> None:
        secret_wh_token = self._ardtg_server.get_secret_webhook_token()
        if secret_wh_token is None:
            raise AppRuntimeNoneWebhookTokenError

        _ = self._bot.set_webhook(
            url=self._ardtg_server.get_webhook_full_url(),
            allowed_updates=ALLOWED_UPDATES_LIST,
            secret_token=secret_wh_token,
        )
