from typing import TYPE_CHECKING, override

import telebot
import telebot.types as telebot_types
from telebot.formatting import escape_markdown

from ardtg.domain.task import TaskError
from ardtg.telegram.errors import handle_unexpected_exception
from ardtg.telegram.service import CommandPrompter, MessageHandler

if TYPE_CHECKING:
    from ardtg.domain.task import TasksListService

_COMMAND = "tasks"


class TasksHandler(MessageHandler, CommandPrompter):
    """Handle fetch of the actual tasks config

    Expect call from `/tasks` command
    """

    _task_list_service: TasksListService

    def __init__(self, task_list_service: TasksListService) -> None:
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
            task_list = self._task_list_service.get_list()
        except TaskError as err:
            raise handle_unexpected_exception(
                bot, message.chat.id, "⚠️ Can't get tasks", err
            ) from err

        if len(task_list) <= 0:
            _ = bot.send_message(message.chat.id, "♻️ Has no tasks")
            return

        for task in task_list:
            response = "\n\n".join(
                [
                    f"### ♻️ {task.name}",
                    f"**Schedule:** {escape_markdown(task.schedule)}",
                    f"**State:** {'Enabled' if task.active else 'Disabled'}",
                    f"**Execution:** {'Once' if task.oneshot else 'Regular'}",
                    f"**Recipients:** {','.join(task.recipients)}",
                    f"**Description:** {escape_markdown(task.description)}",
                ]
            )
            rich_message_input = telebot_types.InputRichMessage(
                markdown=response,
            )
            _ = bot.send_rich_message(
                chat_id=message.chat.id,
                rich_message=rich_message_input,
            )
