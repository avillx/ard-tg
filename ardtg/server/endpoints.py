import hmac
import json
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Protocol, override

import telebot
from telebot import types as telebot_types

from ardtg.domain.attach import (
    AttachEnsureContactError,
    AttachIsSuperflousError,
    AttachSendMessageError,
    AttachUnknownContactError,
)
from ardtg.domain.contacts import ContactsGetError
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


class ValidationError(Exception):
    problem: str

    def __init__(self, problem: str) -> None:
        self.problem = f"validation failed: {problem}"


class WebhookHandler(EndpointHandler):
    """Serve the `/bot` endpoint that receives Telegram bot requests."""

    _bot: telebot.TeleBot
    _secret_token: str

    def __init__(self, bot: telebot.TeleBot, secret_token: str) -> None:
        super().__init__()
        self._bot = bot
        self._secret_token = secret_token

    @override
    def handle(self, headers: Message[str, str], body: bytes) -> Response:

        # virefy header token
        if not hmac.compare_digest(
            headers.get("X-Telegram-Bot-Api-Secret-Token", ""),
            self._secret_token,
        ):
            return Response(HTTP_STATUS_FORBIDDEN)

        json_dictionary = json.loads(body)  # pyright: ignore[reportAny]
        update = telebot_types.Update.de_json(json_dictionary)  # pyright: ignore[reportAny]
        if update is None:
            return Response(HTTP_STATUS_INTERNAL_ERROR)

        self._bot.process_new_updates([update])
        return Response(HTTP_STATUS_OK)


class Attacher(Protocol):
    def attach(
        self,
        session_id: SessionID,
        chat_id: int,
        message: str,
        await_time: float,
    ) -> None: ...


@dataclass
class AttachRequest:
    session_id: str
    chat_id: int
    message: str
    await_time: float

    @staticmethod
    def from_dict(data: dict[str, str]) -> AttachRequest:

        session_id = data.get("session_id")
        chat_id_raw = data.get("chat_id")
        message = data.get("message")
        await_time_raw = data.get("await_time")

        if not isinstance(session_id, str) or session_id is None or session_id == "":
            raise ValidationError("session_id required")

        if not isinstance(message, str) or message is None:
            raise ValidationError("message required")

        if await_time_raw is None:
            raise ValidationError("await_time required")

        if chat_id_raw is None:
            raise ValidationError("chat_id required")

        try:
            chat_id = int(chat_id_raw)
        except ValueError as err:
            raise ValidationError("chat_id field is not int") from err

        try:
            await_time = float(await_time_raw)
        except ValueError as err:
            raise ValidationError("await_time field is not float") from err

        return AttachRequest(
            chat_id=chat_id,
            await_time=await_time,
            message=message,
            session_id=session_id,
        )


class AttachSessionHandler(EndpointHandler):
    """Serve the `/attach` endpoint

    responses:
        - 200
        - 400 with failed validations explanation
    """

    _attacher: Attacher
    _logger: logging.Logger

    def __init__(self, attacher: Attacher, logger: logging.Logger) -> None:
        self._logger = logger.getChild("AttachEndpoint")
        self._attacher = attacher

    @override
    def handle(self, headers: Message[str, str], body: bytes) -> Response:  # noqa: PLR0911

        try:
            request: dict[str, Any] = json.loads(body)  # pyright: ignore[reportExplicitAny, reportAny]
        except Exception:  # noqa: BLE001 - any parse failure means bad request
            return Response(HTTP_STATUS_BAD_REQUEST)

        try:
            req = AttachRequest.from_dict(request)
        except ValidationError as err:
            return ErrorResponse(
                HTTP_STATUS_BAD_REQUEST,
                f"Bad request: {err.problem}",
            )

        try:
            self._attacher.attach(
                chat_id=req.chat_id,
                session_id=req.session_id,
                message=req.message,
                await_time=float(req.await_time),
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
                f"user {req.chat_id} already recive your messages",
            )
        except AttachSendMessageError as err:
            self._logger.error(
                "can't attach session: %s. for chat_id: %s. cause: %s",
                req.session_id,
                req.chat_id,
                err,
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

    def __init__(self, contact_storage: ContactStorage, logger: logging.Logger) -> None:
        super().__init__()
        self._contact_storage = contact_storage
        self._logger = logger

    @override
    def handle(self, headers: Message[str, str], body: bytes) -> Response:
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
    def handle(self, headers: Message[str, str], body: bytes) -> Response:
        return Response(HTTP_STATUS_OK)
