from typing import TYPE_CHECKING, override

import telebot
import telebot.types as telebot_types

from ardtg.domain.activity import ActivityError
from ardtg.telegram.errors import handle_unexpected_exception
from ardtg.telegram.service import CommandPrompter, MessageHandler

if TYPE_CHECKING:
    from ardtg.domain.activity import TodayActivity

_COMMAND = "activity"


class ActivityHandler(MessageHandler, CommandPrompter):
    """Handle fetch of recent agent activity, if any

    Expect call from `/activity` command
    """

    _today_activity: TodayActivity

    def __init__(self, today_activity: TodayActivity) -> None:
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
            today_activity = self._today_activity.get_today_activity()
        except ActivityError as err:
            raise handle_unexpected_exception(
                bot, message.chat.id, "⚠️ Can't get today activity", err
            ) from err

        if len(today_activity) <= 0:
            _ = bot.send_message(message.chat.id, "🗂 Agent has no activity for today")
            return

        msg = "\n".join([activity.content for activity in today_activity])

        rich_message = telebot_types.InputRichMessage(
            markdown=msg,
        )

        _ = bot.send_rich_message(
            chat_id=message.chat.id,
            rich_message=rich_message,
        )
