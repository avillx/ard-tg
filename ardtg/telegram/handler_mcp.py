from typing import TYPE_CHECKING, override

import telebot
import telebot.types as telebot_types
from telebot.formatting import escape_markdown, format_text

from ardtg.domain.mcp import MCPError
from ardtg.telegram.service import CommandPrompter, MessageHandler

if TYPE_CHECKING:
    from ardtg.domain.mcp import MCPRepo

_COMMAND = "mcp"


class MCPHandler(MessageHandler, CommandPrompter):
    """Handle fetch of the actual MCP list.

    Expect call from `/mcp` command. Also allow mcp servers names as arguments,
    e.g. `/mcp some-mcp-server some-other`.
    """

    _mcp_repo: MCPRepo

    def __init__(self, mcp_repo: MCPRepo):
        self._mcp_repo = mcp_repo

    @override
    def command_prompt(self) -> tuple[str, str]:
        return _COMMAND, "⚒️ Show list of MCP servers"

    @override
    def register_on(self, bot: telebot.TeleBot) -> None:
        bot.register_message_handler(self.handle, commands=[_COMMAND], pass_bot=True)

    @override
    def handle(self, message: telebot_types.Message, bot: telebot.TeleBot) -> None:

        try:
            mcp_servers_list = self._mcp_repo.mcp_list()
        except MCPError as err:
            _ = bot.send_message(message.chat.id, "⚠️ Agent error: can't get mcp's")
            raise err

        if len(mcp_servers_list) <= 0:
            _ = bot.send_message(message.chat.id, "⚒️ Has no mcp servers")
            return

        response: list[str] = ["## ⚒️ MCP servers:"]
        for name in mcp_servers_list:
            response.append(escape_markdown(f"- {name}"))

        rich_message = telebot_types.InputRichMessage(
            markdown=format_text(*response)
        )

        _ = bot.send_rich_message(
            chat_id=message.chat.id,
            rich_message=rich_message,
        )
