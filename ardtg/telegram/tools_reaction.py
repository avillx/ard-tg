from typing import override

import telebot
import telebot.types as telebot_types

from ardtg.domain.chat import Tool, ToolArgs
from ardtg.domain.tool import ToolExecutionError
from ardtg.telegram.chat_event_handler import GATEWAY_TOOL_PREFIX
from ardtg.telegram.handler_general_message import NO_MESSAGE_ID

# pytelebot has no this reactions list.
# This list from docs https://core.telegram.org/bots/api#reactiontype
EMOJI_LIST = [
    "❤",
    "👍",
    "👎",
    "🔥",
    "🥰",
    "👏",
    "😁",
    "🤔",
    "🤯",
    "😱",
    "🤬",
    "😢",
    "🎉",
    "🤩",
    "🤮",
    "💩",
    "🙏",
    "👌",
    "🕊",
    "🤡",
    "🥱",
    "🥴",
    "😍",
    "🐳",
    "❤‍🔥",
    "🌚",
    "🌭",
    "💯",
    "🤣",
    "⚡",
    "🍌",
    "🏆",
    "💔",
    "🤨",
    "😐",
    "🍓",
    "🍾",
    "💋",
    "🖕",
    "😈",
    "😴",
    "😭",
    "🤓",
    "👻",
    "👨‍💻",
    "👀",
    "🎃",
    "🙈",
    "😇",
    "😨",
    "🤝",
    "✍",
    "🤗",
    "🫡",
    "🎅",
    "🎄",
    "☃",
    "💅",
    "🤪",
    "🗿",
    " 🆒 ",
    "💘",
    "🙉",
    "🦄",
    "😘",
    "💊",
    "🙊",
    "😎",
    "👾",
    "🤷‍♂",
    "🤷",
    "🤷‍♀",
    "😡",
]


class SetReactionToolsFactory:
    def get_tools(
        self, chat_id: int, message_id: int | NO_MESSAGE_ID, bot: telebot.TeleBot
    ) -> list[Tool]:
        return [SetReactionTool(bot, chat_id, message_id)]


class SetReactionTool(Tool):
    _bot: telebot.TeleBot
    _chat_id: int
    _message_id: int | NO_MESSAGE_ID

    def __init__(self, bot: telebot.TeleBot, chat_id: int, message_id: int | NO_MESSAGE_ID) -> None:
        self._bot = bot
        self._chat_id = chat_id
        self._message_id = message_id
        super().__init__(
            name=GATEWAY_TOOL_PREFIX + "set_reaction",
            description="Set emoji reaction at last user message. If user last action is message",
            schema={
                "type": "object",
                "properties": {
                    "emoji": {
                        "type": "string",
                        "description": "Emoji for set as reaction",
                        "enum": EMOJI_LIST,
                    },
                },
                "required": ["emoji"],
            },
        )

    @override
    def execute(self, args: ToolArgs) -> str:
        if self._message_id == NO_MESSAGE_ID:
            return "Has no last messasge id. More likely last event is not a user message"

        e = args.get("emoji")
        if not isinstance(e, str) or e == "":
            return "Emoji is required"

        if EMOJI_LIST.count(e) == 0:
            return f"Unsupproted reaction: {e}. Choose one from enum"

        try:
            raction = telebot_types.ReactionTypeEmoji(e)
            self._bot.set_message_reaction(
                chat_id=self._chat_id,
                message_id=self._message_id,
                reaction=[raction],
                is_big=True,
            )
        except Exception as err:
            raise ToolExecutionError("Reaction is not setted.", str(err)) from err

        return "Reaction setted on user message"
