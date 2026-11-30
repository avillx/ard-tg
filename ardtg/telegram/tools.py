from abc import ABC, abstractmethod
from pathlib import Path
from typing import override

import telebot
from telebot import types as telebot_types

from ardtg.domain.chat import Tool, ToolArgs

from ardtg.domain.tool import ToolExecutionError


class FSToolsFactory:
    def get_tools(self, chat_id: int, bot: telebot.TeleBot) -> list[Tool]:
        return [
            SendPhotoTool(
                bot=bot,
                chat_id=chat_id,
            ),
            SendFileTool(
                bot=bot,
                chat_id=chat_id,
            ),
            SendVoiceTool(
                bot=bot,
                chat_id=chat_id,
            ),
        ]


class TelegramFileTool(Tool,ABC):
    @abstractmethod
    def _send_file(self,input_file: telebot_types.InputFile) -> None:
        ...

    @override
    def execute(self, args: ToolArgs) -> str:
        p = args.get("path")
        if not isinstance(p, str) or p == "":
            return "path is required"
        with Path(p).open("rb") as f:
            input_file = telebot_types.InputFile(f)
            try:
                self._send_file(input_file)
            except Exception as err:
                raise ToolExecutionError() from err
        return "sended"

class SendPhotoTool(TelegramFileTool):
    _bot: telebot.TeleBot
    _chat_id: int

    def __init__(self, bot: telebot.TeleBot, chat_id: int):
        self._bot = bot
        self._chat_id = chat_id
        super().__init__(
            name="send_photo",
            description="sends photo in actial chat",
            schema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "absolute path to photo",
                    }
                },
                "required": ["path"],
            },
        )

    @override
    def _send_file(self,input_file: telebot_types.InputFile) -> None:
        _ = self._bot.send_photo(chat_id=self._chat_id, photo=input_file)


class SendFileTool(TelegramFileTool):
    _bot: telebot.TeleBot
    _chat_id: int

    def __init__(self, bot: telebot.TeleBot, chat_id: int):
        self._bot = bot
        self._chat_id = chat_id
        super().__init__(
            name="send_document",
            description="attach file to conversation as document",
            schema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "absolute path to file",
                    }
                },
                "required": ["path"],
            },
        )

    @override
    def _send_file(self,input_file: telebot_types.InputFile) -> None:
        _ = self._bot.send_document(chat_id=self._chat_id, document=input_file)


class SendVoiceTool(TelegramFileTool):
    _bot: telebot.TeleBot
    _chat_id: int

    def __init__(self, bot: telebot.TeleBot, chat_id: int):
        self._bot = bot
        self._chat_id = chat_id
        super().__init__(
            name="send_voice",
            description="attach file to conversation as voice message",
            schema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "absolute path to .ogg, .mp3",
                    }
                },
                "required": ["path"],
            },
        )

    @override
    def _send_file(self,input_file: telebot_types.InputFile) -> None:
        _ = self._bot.send_voice(chat_id=self._chat_id, voice=input_file)
