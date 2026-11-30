from typing import TYPE_CHECKING, override

import telebot
import telebot.types as telebot_types
from telebot.formatting import format_text

from ardtg.domain.activity import ActivityError
from ardtg.telegram.service import CommandPrompter, MessageHandler

if TYPE_CHECKING:
    from ardtg.domain.activity import TodayActivity

_COMMAND = "activity"


class ActivityHandler(MessageHandler, CommandPrompter):
    """Handle fetch of recent agent activity, if any

    Expect call from `/activity` command
    """

    _today_activity: TodayActivity

    def __init__(self, today_activity: TodayActivity):
        self._today_activity = today_activity

    @override
    def command_prompt(self) -> tuple[str, str]:
        return _COMMAND, "🗂 Show recent activity"

    @override
    def register_on(self, bot: telebot.TeleBot) -> None:
        bot.register_message_handler(self.handle, commands=[_COMMAND], pass_bot=True)

    @override
    def handle(self, message: telebot_types.Message, bot: telebot.TeleBot) -> None:
        try:
            today_activity = self._today_activity.get_activity()
        except ActivityError as err:
            _ = bot.send_message(message.chat.id, "⚠️ Agent error: can't get today activity")
            raise err

        if len(today_activity) <= 0:
            _ = bot.send_message(message.chat.id, "🗂 Agent has no activity for today")
            return

        rich_message = telebot_types.InputRichMessage(
            markdown=format_text(*today_activity,"\n\n")
        )

        _ = bot.send_rich_message(
            chat_id=message.chat.id,
            rich_message=rich_message,
        )
