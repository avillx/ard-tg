from abc import ABC, abstractmethod
from pathlib import Path
from typing import TYPE_CHECKING, override

from telebot.types import InputFile

from ardtg.domain.chat import Tool, ToolArgs, ToolSchema
from ardtg.domain.tool import ToolExecutionError
from ardtg.telegram.chat_event_handler import GATEWAY_TOOL_PREFIX

if TYPE_CHECKING:
    from telebot import TeleBot

    from ardtg.telegram.handler_general_message import NO_MESSAGE_ID


class FSToolsFactory:
    _agent_folder_path: str

    def __init__(self, agent_folder_path: str) -> None:
        self._agent_folder_path = agent_folder_path

    def get_tools(
        self,
        chat_id: int,
        message_id: int | NO_MESSAGE_ID,  # noqa: ARG002 required for Protocol signature
        bot: TeleBot,
    ) -> list[Tool]:
        return [
            SendPhotoTool(
                bot=bot,
                chat_id=chat_id,
                path_prefix=self._agent_folder_path,
            ),
            SendFileTool(
                bot=bot,
                chat_id=chat_id,
                path_prefix=self._agent_folder_path,
            ),
            SendVoiceTool(
                bot=bot,
                chat_id=chat_id,
                path_prefix=self._agent_folder_path,
            ),
        ]


class TelegramFileTool(Tool, ABC):
    _path_prefix: str

    def __init__(self, path_prefix: str, name: str, description: str, schema: ToolSchema) -> None:
        self._path_prefix = path_prefix
        super().__init__(name, description, schema)

    @abstractmethod
    def _send_file(self, input_file: InputFile) -> None: ...

    @override
    def execute(self, args: ToolArgs) -> str:
        path_raw = args.get("path")
        if not isinstance(path_raw, str) or path_raw == "":
            return "path is required"

        p = Path(path_raw)

        if p.is_absolute():
            return "Absoulte path is not allowed. Path must be relative for cwd."

        try:
            with (Path(self._path_prefix) / p).open("rb") as f:
                input_file = InputFile(f, file_name=p.name)
                self._send_file(input_file)
        except Exception as err:
            raise ToolExecutionError("file not sended.", str(err)) from err

        return "sended"


class SendPhotoTool(TelegramFileTool):
    _bot: TeleBot
    _chat_id: int

    def __init__(self, bot: TeleBot, chat_id: int, path_prefix: str) -> None:
        self._bot = bot
        self._chat_id = chat_id
        super().__init__(
            path_prefix=path_prefix,
            name=GATEWAY_TOOL_PREFIX + "send_photo",
            description="Sends photo in actial chat",
            schema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Relative path to photo",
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

    def __init__(self, bot: TeleBot, chat_id: int, path_prefix: str) -> None:
        self._bot = bot
        self._chat_id = chat_id
        super().__init__(
            path_prefix=path_prefix,
            name=GATEWAY_TOOL_PREFIX + "send_document",
            description="Attach file to conversation as document",
            schema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Relative path to file",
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
            visible_file_name=input_file.file_name,
        )


class SendVoiceTool(TelegramFileTool):
    _bot: TeleBot
    _chat_id: int

    def __init__(self, bot: TeleBot, chat_id: int, path_prefix: str) -> None:
        self._bot = bot
        self._chat_id = chat_id
        super().__init__(
            path_prefix=path_prefix,
            name=GATEWAY_TOOL_PREFIX + "send_voice",
            description="Attach file to conversation as voice message",
            schema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Relative path to .ogg, .mp3",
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
