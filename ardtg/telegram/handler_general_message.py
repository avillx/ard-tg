from datetime import datetime
from typing import TYPE_CHECKING, Protocol, override

import telebot  # noqa: TC002 - telebot inspect signature of middlewares and handlers
import telebot.types as telebot_types  # noqa: TC002 - telebot inspect signature of middlewares and handlers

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
from ardtg.storage.filestorage import StorageError
from ardtg.telegram.attachments import Attachment, AttachmentError, extract_attachments
from ardtg.telegram.chat_event_handler import TelegramEventHandler
from ardtg.telegram.rich_message import RichMessage
from ardtg.telegram.service import MessageHandler
from ardtg.telegram.typing_action import TypingAction

if TYPE_CHECKING:
    import logging

    from ardtg.domain.tool import ToolExecutor
    from ardtg.storage.filestorage import Storage


class TelegramToolFactory(Protocol):
    def get_tools(self, chat_id: int, bot: telebot.TeleBot) -> list[Tool]: ...


class GeneralMessageHandler(MessageHandler):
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

        def allow_all(_message: telebot_types.Message) -> bool:
            return True

        bot.register_message_handler(
            self.handle,
            func=allow_all,
            pass_bot=True,
        )

    @override
    def handle(self, message: telebot_types.Message, bot: telebot.TeleBot) -> None:
        with TypingAction(bot, message.chat.id, self._logger) as typing_action:
            rich_message = RichMessage(
                chat_id=message.chat.id,
                bot=bot,
                draft_id=1,
                logger=self._logger,
            )

            try:
                self._run_chat(rich_message, typing_action, bot, message)

            except ChatRunningConsolidationError:
                rich_message.send_final_message(
                    "⚠️ Can't run chat when consolidation is running",
                )
                raise
            except ChatGetSessionError:
                rich_message.send_final_message(
                    "⚠️ Can't get agent session",
                )
                raise

            except ChatCantInterruptOnHandlerProblemError:
                rich_message.send_final_message(
                    "⚠️ Get agent event handling problem and can't interrupt agent",
                )
                raise

            except ChatHandlerError:
                rich_message.send_final_message(
                    "⚠️ Can't handle agent event. Agent has been interrupted",
                )
                raise

            except ChatStreamError:
                rich_message.send_final_message(
                    "⚠️ Can't run chat with agent",
                )
                raise

            except StorageError:
                rich_message.send_final_message(
                    "⚠️ Can't save attachment, agent gateway problem, not telegram",
                )
                raise

            except AttachmentError:
                rich_message.send_final_message(
                    "⚠️ Can't get attachment, telegram problem",
                )
                raise

            else:
                rich_message.send_final_message()

    def _run_chat(
        self,
        rich_message: RichMessage,
        typing_action: TypingAction,
        bot: telebot.TeleBot,
        message: telebot_types.Message,
    ) -> None:
        provided_tools = self._produce_tools(
            chat_id=message.chat.id,
            bot=bot,
        )

        ev_handler = TelegramEventHandler(
            rich_msg=rich_message,
            tool_executor=self._tool_executor,
            tools=provided_tools,
            typing=typing_action,
        )

        text_message = represent_message(
            msg=message,
            additional_lines=self._resolve_attachments(bot, message),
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

    def _produce_tools(self, chat_id: int, bot: telebot.TeleBot) -> list[Tool]:
        tools: list[Tool] = []
        for factory in self._tool_factories:
            factory_tools = factory.get_tools(chat_id, bot)
            tools.extend(factory_tools)
        return tools


def represent_message(msg: telebot_types.Message, additional_lines: list[str]) -> str:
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
