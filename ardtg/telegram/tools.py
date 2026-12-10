from abc import ABC, abstractmethod
from pathlib import Path
from typing import TYPE_CHECKING, override

from telebot.types import InputFile

from ardtg.domain.chat import Tool, ToolArgs
from ardtg.domain.tool import ToolExecutionError

if TYPE_CHECKING:
    from telebot import TeleBot


class FSToolsFactory:
    def get_tools(self, chat_id: int, bot: TeleBot) -> list[Tool]:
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


class TelegramFileTool(Tool, ABC):
    @abstractmethod
    def _send_file(self, input_file: InputFile) -> None: ...

    @override
    def execute(self, args: ToolArgs) -> str:
        p = args.get("path")
        if not isinstance(p, str) or p == "":
            return "path is required"

        if Path(p).is_absolute():
            return "Absoulte path is not allowed. Path must be relative for cwd."

        try:
            with Path(p).open("rb") as f:
                input_file = InputFile(f)
        except Exception as err:
            raise ToolExecutionError("can't read file.", str(err)) from err

        try:
            self._send_file(input_file)
        except Exception as err:
            raise ToolExecutionError("file not sended.", str(err)) from err

        return "sended"


class SendPhotoTool(TelegramFileTool):
    _bot: TeleBot
    _chat_id: int

    def __init__(self, bot: TeleBot, chat_id: int) -> None:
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
                        "description": "relative path to photo",
                    },
                },
                "required": ["path"],
            },
        )

    @override
    def _send_file(self, input_file: InputFile) -> None:
        _ = self._bot.send_photo(
            chat_id=self._chat_id,
            photo=input_file,
        )


class SendFileTool(TelegramFileTool):
    _bot: TeleBot
    _chat_id: int

    def __init__(self, bot: TeleBot, chat_id: int) -> None:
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
                        "description": "relative path to file",
                    },
                },
                "required": ["path"],
            },
        )

    @override
    def _send_file(self, input_file: InputFile) -> None:
        _ = self._bot.send_document(
            chat_id=self._chat_id,
            document=input_file,
        )


class SendVoiceTool(TelegramFileTool):
    _bot: TeleBot
    _chat_id: int

    def __init__(self, bot: TeleBot, chat_id: int) -> None:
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
                        "description": "relative path to .ogg, .mp3",
                    },
                },
                "required": ["path"],
            },
        )

    @override
    def _send_file(self, input_file: InputFile) -> None:
        _ = self._bot.send_voice(
            chat_id=self._chat_id,
            voice=input_file,
        )
