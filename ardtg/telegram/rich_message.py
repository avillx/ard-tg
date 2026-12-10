from typing import TYPE_CHECKING

import telebot
import telebot.formatting as fmt
import telebot.types as telebot_types

if TYPE_CHECKING:
    import logging


class SendDraftError(Exception):
    pass


class SendMessageError(Exception):
    pass


class RichMessage:
    _bot: telebot.TeleBot
    _draft_id: int
    _chat_id: int
    _last_agent_text: str
    _text_drafts: list[str]
    _is_finally_sended: bool
    _logger: logging.Logger

    def __init__(
        self,
        bot: telebot.TeleBot,
        chat_id: int,
        draft_id: int,
        logger: logging.Logger,
    ) -> None:
        self._bot = bot
        self._draft_id = draft_id
        self._chat_id = chat_id
        self._last_agent_text = ""
        self._text_drafts = []
        self._is_finally_sended = False
        self._logger = logger.getChild("Telegram.RichMessage")

    def extend_draft(self, text: str) -> None:
        if text == "":
            return

        self._last_agent_text = text
        self._text_drafts.append(text)
        self._send_reduced_steps()

    def _send_reduced_steps(self) -> None:
        draft = "\n\n".join(self._text_drafts)
        text = draft.strip()
        if text == "":
            # nothing to send
            return
        self._send_draft(text)

    def _send_draft(self, text: str) -> None:
        rich_message = telebot_types.InputRichMessage(
            markdown=text,
        )
        try:
            _ = self._bot.send_rich_message_draft(
                chat_id=self._chat_id,
                draft_id=self._draft_id,
                rich_message=rich_message,
            )
        except Exception as err:
            raise SendDraftError(f"cause when sending rich message draft: {err}") from err

    def send_final_message(self, text: str | None = None) -> None:
        if self._is_finally_sended:
            return

        if text is None:
            text = self._last_agent_text

        if text == "":
            # Is a decigion, when agent want to say nothing: in case user recieve "..." draft
            # and after timeout draft expires, this because telegram has no api to immideately
            # delete message draft
            self._send_draft("...")
        else:
            self._send_with_fallback(text.strip())

        self._is_finally_sended = True

    def _send_with_fallback(self, text: str) -> None:
        try:
            self._send_rich_message(text)
        except Exception as err:  # noqa: BLE001 - rich messages are optional for the bot
            # A failed rich message falls back to plain text, which may fail as well and
            # must not break the update processing.
            self._logger.warning("cant send rich message, fallback is used: %s", err)
        else:
            return

        try:
            self._send_message(text)
        except Exception as err:
            raise SendMessageError(f"send rich message and it fallback failed {err}") from err

    def _send_message(self, text: str) -> None:
        _ = self._bot.send_message(
            chat_id=self._chat_id,
            text=fmt.escape_markdown(text),
        )

    def _send_rich_message(self, text: str) -> None:
        _ = self._bot.send_rich_message(
            chat_id=self._chat_id,
            rich_message=telebot_types.InputRichMessage(markdown=text),
        )
