from typing import TYPE_CHECKING, override

import telebot  # noqa: TC002 - telebot inspect signature of middlewares and handlers
import telebot.types as telebot_types  # noqa: TC002 - telebot inspect signature of middlewares and handlers

from ardtg.domain.consolidation import (
    ConsolidationAlreadyRunningError,
    ConsolidationEventHandler,
    ConsolidationHandlerError,
    ConsolidationRunningChatError,
    ConsolidationStreamError,
    Consolidator,
)
from ardtg.telegram.rich_message import RichMessage
from ardtg.telegram.service import CommandPrompter, MessageHandler
from ardtg.telegram.typing_action import TypingAction

if TYPE_CHECKING:
    import logging

    from ardtg.domain.chat import CompletionEvent, ErrorEvent

CONSOLIDATION_DRAFT_ID = 2
_COMMAND = "consolidate"


class TelegramConsolidationEventHandler(ConsolidationEventHandler):
    _rich_message: RichMessage

    def __init__(self, rich_message: RichMessage) -> None:
        super().__init__()
        self._rich_message = rich_message

    @override
    def process_completion(self, event: CompletionEvent) -> None:
        if event.completion != "":
            self._rich_message.extend_draft(event.completion)

    @override
    def process_error(self, err: ErrorEvent) -> None:
        self._rich_message.extend_draft(f"⚠️ Consolidator error: {err.cause}")


class ConsolidationHandler(MessageHandler, CommandPrompter):
    """Handle requests for consolidation

    Expect call from `/consolidate` command
    """

    _consolidator: Consolidator
    _logger: logging.Logger

    def __init__(self, consolidator: Consolidator, logger: logging.Logger) -> None:
        self._consolidator = consolidator
        self._logger = logger.getChild("Telegram.ConsolidationHandler")

    @override
    def command_prompt(self) -> tuple[str, str]:
        return _COMMAND, "💾 Start memory consolidation process"

    @override
    def register_on(self, bot: telebot.TeleBot) -> None:
        bot.register_message_handler(self.handle, commands=[_COMMAND], pass_bot=True)

    @override
    def handle(self, message: telebot_types.Message, bot: telebot.TeleBot) -> None:
        rich_message = RichMessage(
            chat_id=message.chat.id,
            bot=bot,
            draft_id=CONSOLIDATION_DRAFT_ID,
            logger=self._logger,
        )
        rich_message.extend_draft("💾 Consolidation...")

        with TypingAction(bot, message.chat.id, self._logger) as typing_action:
            try:
                self._consolidator.consolidate(
                    TelegramConsolidationEventHandler(rich_message=rich_message),
                )

            except ConsolidationHandlerError:
                rich_message.send_final_message("⚠️ Can't handle consolidation messages")
                raise
            except ConsolidationStreamError:
                rich_message.send_final_message(
                    "⚠️ Consolidation can't be started",
                )
                raise
            except ConsolidationRunningChatError:
                rich_message.send_final_message(
                    "⚠️ Consolidation can't be started when agent chat is running",
                )
                raise
            except ConsolidationAlreadyRunningError:
                rich_message.send_final_message("⚠️ Consolidation already is running")
                raise
            else:
                rich_message.send_final_message("💾 Consolidation done")
            finally:
                typing_action.stop_typing()
