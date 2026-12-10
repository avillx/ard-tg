from datetime import datetime
from typing import TYPE_CHECKING, Protocol, override

import telebot
import telebot.types as telebot_types

from ardtg.domain.chat import (
    Chat,
    ChatCantInterruptOnHandlerProblemError,
    ChatGetSessionError,
    ChatHandlerError,
    ChatRunningConsolidationError,
    ChatStreamError,
    ContentPart,
    Tool,
)
from ardtg.domain.error import ARDTGError
from ardtg.storage.filestorage import FileStorageError
from ardtg.telegram.attachments import (
    Attachment,
    AttachmentError,
    AttachmentTooBigFileError,
    extract_attachments,
)
from ardtg.telegram.chat_event_handler import TelegramEventHandler
from ardtg.telegram.errors import TelegramHandlerError, get_error_message
from ardtg.telegram.rich_message import RichMessage
from ardtg.telegram.service import TelegramHandler
from ardtg.telegram.typing_action import TypingAction

if TYPE_CHECKING:
    import logging

    from ardtg.domain.tool import ToolExecutor
    from ardtg.storage.filestorage import Storage

ERROR_MESSAGES: dict[type, str] = {
    ChatRunningConsolidationError: "⚠️ Can't run chat when consolidation is running",
    ChatGetSessionError: "⚠️ Can't get agent session",
    ChatCantInterruptOnHandlerProblemError: "⚠️ Get agent event handling problem."
    "Agent is not interrupt",
    ChatHandlerError: "⚠️ Can't handle agent event. Agent has been interrupted",
    ChatStreamError: "⚠️ Can't run chat with agent",
    FileStorageError: "⚠️ Can't save attachment, agent gateway problem, not telegram",
    AttachmentTooBigFileError: "⚠️ file is too big. 20mb is limit",
    AttachmentError: "⚠️ Can't get attachment, telegram problem",
    Exception: "⚠️ Unexpected problem",
}

NO_MESSAGE_ID = sentinel("NO_MESSAGE_ID")


class GeneralMessageError(ARDTGError):
    def __init__(self, cause: str) -> None:
        super().__init__("GeneralMessage Handler", cause)


class TelegramToolFactory(Protocol):
    def get_tools(
        self, chat_id: int, message_id: int | NO_MESSAGE_ID, bot: telebot.TeleBot
    ) -> list[Tool]: ...


class GeneralMessageHandler(TelegramHandler):
    """Handler to process all raw messages to agent."""

    _chat: Chat
    _tool_factories: list[TelegramToolFactory]
    _storage: Storage
    _tool_executor: ToolExecutor
    _logger: logging.Logger

    def __init__(
        self,
        chat: Chat,
        tool_factories: list[TelegramToolFactory],
        storage: Storage,
        tool_executor: ToolExecutor,
        logger: logging.Logger,
    ) -> None:
        self._chat = chat
        self._tool_factories = tool_factories
        self._tool_executor = tool_executor
        self._storage = storage
        self._logger = logger.getChild("Telegram.GeneralMessageHandler")

    @override
    def register_on(self, bot: telebot.TeleBot) -> None:
        self._register_message_handler(bot)
        self._register_reaction_handler(bot)

    def _register_message_handler(self, bot: telebot.TeleBot) -> None:
        def allow_messages(
            _upd: telebot_types.Message,
        ) -> bool:
            return True

        bot.register_message_handler(
            self.handle_message,
            func=allow_messages,
            pass_bot=True,
        )

    def _register_reaction_handler(self, bot: telebot.TeleBot) -> None:
        def allow_message_reactions(
            _upd: telebot_types.MessageReactionUpdated,
        ) -> bool:
            return True

        bot.register_message_reaction_handler(
            self.handle_reaction,
            func=allow_message_reactions,
            pass_bot=True,
        )

    def handle_message(
        self,
        message: telebot_types.Message,
        bot: telebot.TeleBot,
    ) -> None:
        self._handle_update(bot, message)

    def handle_reaction(
        self,
        reaction: telebot_types.MessageReactionUpdated,
        bot: telebot.TeleBot,
    ) -> None:
        self._handle_update(bot, reaction)

    def _handle_update(
        self,
        bot: telebot.TeleBot,
        upd: telebot_types.Message | telebot_types.MessageReactionUpdated,
    ) -> None:
        chat_id = upd.chat.id
        with TypingAction(bot, chat_id, self._logger) as typing_action:
            rich_message = RichMessage(
                chat_id=chat_id,
                bot=bot,
                draft_id=1,
                logger=self._logger,
            )

            try:
                self._run_chat(
                    rich_message=rich_message,
                    typing_action=typing_action,
                    provided_tools=self._produce_tools(upd, bot),
                    text_message=self._resolve_update(bot, upd),
                )
            except GeneralMessageError as err:
                # No need to respond back. Propogate only for Log this case
                raise TelegramHandlerError(err) from err
            except Exception as err:
                rich_message.send_final_message(get_error_message(ERROR_MESSAGES, err))
                raise TelegramHandlerError(err) from err
            else:
                rich_message.send_final_message()

    def _run_chat(
        self,
        rich_message: RichMessage,
        typing_action: TypingAction,
        provided_tools: list[Tool],
        text_message: str,
    ) -> None:

        ev_handler = TelegramEventHandler(
            rich_msg=rich_message,
            tool_executor=self._tool_executor,
            tools=provided_tools,
            typing=typing_action,
        )

        request = ContentPart(
            text=text_message,
            image_url="",
        )

        self._chat.chat(
            request=request,
            event_handler=ev_handler,
            provided_tools=provided_tools,
        )

    def _resolve_attachments(
        self,
        bot: telebot.TeleBot,
        message: telebot_types.Message,
    ) -> list[str]:
        atts = extract_attachments(
            bot=bot,
            msg=message,
        )
        return self._save_attachments(atts)

    def _save_attachments(self, atts: list[Attachment]) -> list[str]:
        attachments_info: list[str] = []
        for att in atts:
            self._storage.save(att.get_file_name(), att.get_bytes())
            attachments_info.append(f"attachment tmp/{att.get_file_name()} saved")

        return attachments_info

    def _produce_tools(
        self,
        upd: telebot_types.Message | telebot_types.MessageReactionUpdated,
        bot: telebot.TeleBot,
    ) -> list[Tool]:

        message_id = upd.message_id if isinstance(upd, telebot_types.Message) else NO_MESSAGE_ID
        return [
            tool
            for factory in self._tool_factories
            for tool in factory.get_tools(upd.chat.id, message_id, bot)
        ]

    def _resolve_update(
        self,
        bot: telebot.TeleBot,
        upd: telebot_types.Message | telebot_types.MessageReactionUpdated,
    ) -> str:
        match upd:
            case telebot_types.Message():
                text_message = _represent_message(
                    msg=upd,
                    additional_lines=self._resolve_attachments(bot, upd),
                )
            case telebot_types.MessageReactionUpdated():
                text_message = _represent_reaction(upd)
        return text_message


def _represent_reaction(reaction_update: telebot_types.MessageReactionUpdated) -> str:
    emoji = ""
    for r in reaction_update.new_reaction:
        match r:
            case telebot_types.ReactionTypeEmoji():
                emoji += r.emoji
            case _:
                raise GeneralMessageError("unsupported reaction type")

    current_time = datetime.now().astimezone().strftime("%y.%m.%d %H:%M")
    user_name = reaction_update.chat.first_name
    return f"# User {user_name} at ({current_time}) send reaction: {emoji}"


def _represent_message(msg: telebot_types.Message, additional_lines: list[str]) -> str:
    current_time = datetime.now().astimezone().strftime("%y.%m.%d %H:%M")
    text = f"# From {msg.chat.first_name} ({current_time}):"

    if msg.text is not None:
        text += f"\n{msg.text}"

    if msg.caption is not None:
        text += f"\n{msg.caption}"

    if msg.sticker is not None:
        text += f"\nSticker: {msg.sticker.emoji}"

    for line in additional_lines:
        text += f"\n{line}"

    return text
