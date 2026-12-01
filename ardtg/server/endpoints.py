import hmac
import json
from typing import TYPE_CHECKING, Any, Protocol, override

import telebot
from domain.attach import (
    AttachEnsureContactError,
    AttachIsSuperflousError,
    AttachSendMessageError,
    AttachUnknownContactError,
)
from domain.contacts import ContactsGetError
from telebot import types as telebot_types

from ardtg.server.http_server import (
    HTTP_STATUS_BAD_REQUEST,
    HTTP_STATUS_FORBIDDEN,
    HTTP_STATUS_INTERNAL_ERROR,
    HTTP_STATUS_OK,
    EndpointHandler,
    ErrorResponse,
    JSONResponse,
    Response,
)

if TYPE_CHECKING:
    import logging
    from email.message import Message

    from ardtg.domain.contacts import Contact
    from ardtg.domain.session import SessionID


class WebhookHandler(EndpointHandler):
    """Serve the `/bot` endpoint that receives Telegram bot requests."""

    _bot: telebot.TeleBot
    _secret_token: str

    def __init__(self, bot: telebot.TeleBot, webhook_url: str, secret_token: str):
        super().__init__()
        self._bot = bot
        self._secret_token = secret_token

    @override
    def handle(self, headers: "Message[str, str]", body: bytes) -> Response:  # noqa

        # virefy header token
        if not hmac.compare_digest(
            headers.get("X-Telegram-Bot-Api-Secret-Token", ""),
            self._secret_token,
        ):
            return Response(HTTP_STATUS_FORBIDDEN)

        try:
            json_dictionary = json.loads(body)  # pyright: ignore[reportAny]
            update = telebot_types.Update.de_json(json_dictionary)  # pyright: ignore[reportAny]
            if update is None:
                raise Exception("telegram send empty update")

            self._bot.process_new_updates([update])
            return Response(HTTP_STATUS_OK)

        except Exception:  # noqa: BLE001 - any failure must answer 500
            return Response(HTTP_STATUS_INTERNAL_ERROR)


class Attacher(Protocol):
    def attach(
        self,
        session_id: SessionID,
        chat_id: int,
        message: str,
        await_time: float,
    ) -> None: ...

class AttachSessionHandler(EndpointHandler):
    """Serve the `/attach` endpoint

    responses:
        - 200
        - 400 with failed validations explanation
    """

    _attacher: Attacher
    _logger: logging.Logger

    def __init__(self, attacher: Attacher, logger: logging.Logger):
        self._logger = logger.getChild("AttachEndpoint")
        self._attacher = attacher

    @override
    def handle(self, headers: "Message[str, str]", body: bytes) -> Response:  # noqa

        try:
            request: dict[str, Any] = json.loads(body)  # pyright: ignore[reportExplicitAny, reportAny]
        except Exception:  # noqa: BLE001 - any parse failure means bad request
            return Response(HTTP_STATUS_BAD_REQUEST)

        # get values
        session_id = request.get("session_id")
        chat_id = request.get("chat_id")
        message = request.get("message")
        await_time = request.get("await_time")

        # validate values
        if not isinstance(session_id, str) or not session_id or session_id == "":
            return ErrorResponse(HTTP_STATUS_BAD_REQUEST, "bad session_id field")

        if not isinstance(chat_id, int) or not chat_id:
            return ErrorResponse(HTTP_STATUS_BAD_REQUEST, "bad chat_id field")

        if not isinstance(message, str) or not message:
            return ErrorResponse(HTTP_STATUS_BAD_REQUEST, "bad message field")

        if not isinstance(await_time, int) or not await_time:
            return ErrorResponse(HTTP_STATUS_BAD_REQUEST, "bad await time field")

        try:
            self._attacher.attach(
                chat_id=chat_id,
                session_id=session_id,
                message=message,
                await_time=float(await_time),
            )


        except AttachUnknownContactError as err:
            return ErrorResponse(
                HTTP_STATUS_BAD_REQUEST,
                f"Contact is not exist: {err}",
            )
        except AttachEnsureContactError:
            return ErrorResponse(
                HTTP_STATUS_INTERNAL_ERROR,
                "gateway error, can't check contacts",
            )
        except AttachIsSuperflousError:
            return ErrorResponse(
                HTTP_STATUS_BAD_REQUEST,
                f"user {chat_id} already recive your messages",
            )
        except AttachSendMessageError as err :
            self._logger.error(
                "can't attach session: %s. for chat_id: %s. cause: %s",
                session_id,chat_id,err
            )
            return Response(HTTP_STATUS_INTERNAL_ERROR)

        return Response(HTTP_STATUS_OK)


class ContactStorage(Protocol):
    def get_contacts(self) -> list[Contact]: ...

class ContactsHandler(EndpointHandler):
    """Serve the `/contacts` endpoint

    responses:
        - 200 + json
        - 500
    """

    _contact_storage: ContactStorage
    _logger: logging.Logger

    def __init__(self, contact_storage: ContactStorage, logger: logging.Logger):
        super().__init__()
        self._contact_storage = contact_storage
        self._logger = logger

    @override
    def handle(self, headers: "Message[str, str]", body: bytes) -> Response:  # noqa
        try:
            contacts = self._contact_storage.get_contacts()
            return JSONResponse(HTTP_STATUS_OK, {"contacts": contacts})

        except ContactsGetError as err:
            self._logger.error("problems with /contacts endpoint: %s", err)
            return Response(HTTP_STATUS_INTERNAL_ERROR)


class HealthHandler(EndpointHandler):
    """Serve the `/health` endpoint

    responses:
        - 200
    """

    @override
    def handle(self, headers: "Message[str, str]", body: bytes) -> Response:  # noqa
        return Response(HTTP_STATUS_OK)
