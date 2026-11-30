from typing import TYPE_CHECKING, override

import telebot
from telebot.formatting import format_text, escape_markdown
import telebot.types as telebot_types

from ardtg.telegram.service import CommandPrompter, MessageHandler

if TYPE_CHECKING:
    from ardtg.domain.task import TasksListService

_COMMAND = "tasks"


class TasksHandler(MessageHandler, CommandPrompter):
    """Handle fetch of the actual tasks config

    Expect call from `/tasks` command
    """

    _task_list_service: TasksListService

    def __init__(self, task_list_service: TasksListService):
        self._task_list_service = task_list_service

    @override
    def command_prompt(self) -> tuple[str, str]:
        return _COMMAND, "♻️ Show tasks"

    @override
    def register_on(self, bot: telebot.TeleBot) -> None:
        bot.register_message_handler(self.handle, commands=[_COMMAND], pass_bot=True)

    @override
    def handle(self, message: telebot_types.Message, bot: telebot.TeleBot) -> None:
        try:
            task_list = self._task_list_service.list()
        except Exception as err:
            _ = bot.send_message(message.chat.id, "⚠️ Agent error: can't get tasks")
            raise err

        if len(task_list) <= 0:
            _ = bot.send_message(message.chat.id, "♻️ Agent return no tasks")
            return

        if len(task_list) <= 0:
            _ = bot.send_message(message.chat.id, "♻️ Has no tasks")
            return

        for task in task_list:
            response = format_text(
                f"**♻️ Task:** {task.name}",
                f"**Schedule:** {escape_markdown(task.schedule)}",
                f"**State:** {"Enabled" if task.active else "Disabled"}",
                f"**Execution:** {"Once" if task.oneshot else "Regular"}",
                f"**Recipients:** {format_text(*task.recipients, ",")}",
                f"**Description:** {escape_markdown(task.description)}",
            )
            rich_message_input = telebot_types.InputRichMessage(
                markdown=response,
            )
            _ = bot.send_rich_message(
                chat_id=message.chat.id,
                rich_message=rich_message_input,
            )
