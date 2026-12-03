from typing import TYPE_CHECKING, override

import telebot
import telebot.types as telebot_types
from telebot.formatting import format_text

from ardtg.domain.mcp import MCPError
from ardtg.telegram.errors import handle_unexpected_exception
from ardtg.telegram.service import CommandPrompter, MessageHandler

if TYPE_CHECKING:
    from ardtg.domain.mcp import MCPList

_COMMAND = "mcp"


class MCPHandler(MessageHandler, CommandPrompter):
    """Handle fetch of the actual MCP list.

    Expect call from `/mcp` command. Also allow mcp servers names as arguments,
    e.g. `/mcp some-mcp-server some-other`.
    """

    _mcp_list: MCPList

    def __init__(self, mcp_list: MCPList) -> None:
        self._mcp_list = mcp_list

    @override
    def command_prompt(self) -> tuple[str, str]:
        return _COMMAND, "⚒️ Show list of MCP servers"

    @override
    def register_on(self, bot: telebot.TeleBot) -> None:
        bot.register_message_handler(self.handle, commands=[_COMMAND], pass_bot=True)

    @override
    def handle(self, message: telebot_types.Message, bot: telebot.TeleBot) -> None:

        try:
            mcp_servers_list = self._mcp_list.mcp_list()
        except MCPError as err:
            raise handle_unexpected_exception(
                bot, message.chat.id, "⚠️ Can't get mcp's", err
            ) from err

        if len(mcp_servers_list) <= 0:
            _ = bot.send_message(message.chat.id, "⚒️ Has no mcp servers")
            return

        response: str = format_text(
            [
                "## ⚒️ MCP servers:",
                *[f"- {name}" for name in mcp_servers_list],
            ],
        )

        rich_message = telebot_types.InputRichMessage(markdown=response)

        _ = bot.send_rich_message(
            chat_id=message.chat.id,
            rich_message=rich_message,
        )
