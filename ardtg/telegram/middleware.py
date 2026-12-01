from typing import TYPE_CHECKING, Protocol, override

from telebot.handler_backends import BaseMiddleware, CancelUpdate

from ardtg.domain.contacts import (
    ContactAlreadyExistError,
    ContactsGetError,
    ContactsSaveError,
)

if TYPE_CHECKING:
    import logging

    import telebot.types as telebot_types


class ContactSink(Protocol):
    def add_contact(self, chat_id: int, name: str): ...


class LoggingMiddleware(BaseMiddleware):
    _log: logging.Logger

    def __init__(self, logger: logging.Logger):
        super().__init__()
        self._log = logger.getChild("Telegram")
        self.update_types: list[str] = ["message", "chosen_inline_result", "chat_join_request"]

    @override
    def pre_process(self, message: telebot_types.Message, data):  # pyright: ignore[reportMissingParameterType,reportUnknownParameterType]
        chat_id = _extract_chat_id(message)
        self._log.info("update in chat: %s", chat_id)

    @override
    def post_process(self, message: telebot_types.Message, data, exception: Exception | None):  # pyright: ignore[reportMissingParameterType,reportUnknownParameterType]
        if exception:
            chat_id = _extract_chat_id(message)
            self._log.error("in chat: %s, cause %s", chat_id, exception)


class UserWhitelistMiddleware(BaseMiddleware):
    _allowed_chats: list[int]
    _log: logging.Logger

    def __init__(self, allowed_chats: list[int], logger: logging.Logger):
        super().__init__()
        self.update_types: list[str] = ["message", "chosen_inline_result", "chat_join_request"]
        self._allowed_chats = allowed_chats
        self._log = logger.getChild("Telegram.UserWhiteList")

    @override
    def pre_process(self, message: telebot_types.Message, data):  # pyright: ignore[reportMissingParameterType,reportUnknownParameterType]

        chat_id = _extract_chat_id(message)
        if chat_id not in self._allowed_chats:
            self._log.warning("update from unallowed chat '%s' ignored", chat_id)
            return CancelUpdate()
        return None

    @override
    def post_process(self, message: telebot_types.Message, data, exception: Exception | None):  # pyright: ignore[reportMissingParameterType,reportUnknownParameterType]
        pass


class UserContactKeeper(BaseMiddleware):
    _contact_sink: ContactSink
    _logger: logging.Logger

    def __init__(self, contact_sink: ContactSink, logger: logging.Logger):
        super().__init__()
        self.update_types: list[str] = ["message", "chosen_inline_result", "chat_join_request"]
        self._contact_sink = contact_sink
        self._logger = logger.getChild("Telegram.ContactMiddleware")

    @override
    def pre_process(self, message: telebot_types.Message, data):  # pyright: ignore[reportMissingParameterType,reportUnknownParameterType]
        chat_id = _extract_chat_id(message)

        name = "unknown"
        if hasattr(message, "chat") and message.chat.first_name:
            name = message.chat.first_name

        try:
            self._contact_sink.add_contact(chat_id, name)
        except ContactAlreadyExistError:
            # Thats mean is a already known contact. no need to save it
            return
        except ContactsGetError as err:
            self._logger.error("contact middleware: %s", err)
        except ContactsSaveError as err:
            self._logger.error("contact middleware: %s", err)
            return

    @override
    def post_process(self, message: telebot_types.Message, data, exception: Exception | None):  # pyright: ignore[reportMissingParameterType,reportUnknownParameterType]
        pass


def _extract_chat_id(message: telebot_types.Message) -> int:
    if hasattr(message, "chat"):
        return message.chat.id
    if hasattr(message, "from_user") and message.from_user:
        return message.from_user.id
    return 0
