from typing import Protocol, override

import telebot
import telebot.types as telebot_types

from ardtg.domain.profile import (
    DEFAULT_PROFILE,
    DEFAULT_PROFILE_STRING_NAME,
    Profile,
    ProfileListError,
    ProfileName,
    ProfileNotExistError,
)
from ardtg.telegram.errors import handle_unexpected_exception
from ardtg.telegram.service import (
    CommandPrompter,
    TelegramHandler,
)

BUTTON_PREFIX = "profile"
_COMMAND = "profile"


class ProfileSetter(Protocol):
    def set_profile(self, profile_name: ProfileName | DEFAULT_PROFILE) -> None: ...


class ProfileList(Protocol):
    def all_profiles(self) -> list[Profile]: ...
    def get_selected_profile(self) -> str | DEFAULT_PROFILE: ...


class ShowProfileHandler(TelegramHandler, CommandPrompter):
    _profile_list: ProfileList

    def __init__(self, profile_list: ProfileList) -> None:
        self._profile_list = profile_list

    @override
    def command_prompt(self) -> tuple[str, str]:
        return _COMMAND, "👤 Show agent profiles"

    @override
    def register_on(self, bot: telebot.TeleBot) -> None:
        bot.register_message_handler(self.handle, commands=[_COMMAND], pass_bot=True)

    def handle(self, message: telebot_types.Message, bot: telebot.TeleBot) -> None:

        try:
            profiles = self._profile_list.all_profiles()
        except ProfileListError:
            _ = bot.send_message(message.chat.id, "⚠️ Can't get profiles")
            raise

        current_profile = self._profile_list.get_selected_profile()

        rich_message = telebot_types.InputRichMessage(
            markdown=self._built_message(profiles, current_profile)
        )

        _ = bot.send_rich_message(
            chat_id=message.chat.id,
            rich_message=rich_message,
            reply_markup=self._built_markup(profiles),
        )

    def _built_message(self, profiles: list[Profile], current: str | DEFAULT_PROFILE) -> str:
        return "\n\n".join(
            [
                "### 👤 Agent profiles:",
                *[
                    f"- **{p.name}**: {p.description}"
                    for p in profiles
                    if p.name is not DEFAULT_PROFILE
                ],
                f"**Selected**: {
                    current if current != DEFAULT_PROFILE else DEFAULT_PROFILE_STRING_NAME
                }",
            ],
        )

    def _built_markup(self, profiles: list[Profile]) -> telebot_types.InlineKeyboardMarkup:
        return telebot_types.InlineKeyboardMarkup(
            row_width=1,
            inline_keyboard=[[profile_to_button(profile) for profile in profiles]],
        )


class SetProfileHandler(TelegramHandler):
    """Handle interrupt of the current session and drop it

    Expect call from `/new` command
    """

    _profile_setter: ProfileSetter

    def __init__(
        self,
        profile_setter: ProfileSetter,
    ) -> None:
        self._profile_setter = profile_setter

    @override
    def register_on(self, bot: telebot.TeleBot) -> None:

        def is_profile_callback(call: telebot_types.CallbackQuery) -> bool:
            if not isinstance(call.data, str):
                return False

            return call.data.startswith(BUTTON_PREFIX)

        bot.register_callback_query_handler(
            callback=self.handle,
            func=is_profile_callback,
            pass_bot=True,
        )

    def handle(self, call: telebot_types.CallbackQuery, bot: telebot.TeleBot) -> None:
        if not isinstance(call.data, str):
            raise TypeError("expected string in callbackdata")

        choice = call.data.split(":", 1)[1]
        chat_id = resolve_chat_id(call)
        message_id = resolve_message_id(call)

        # set defualt if is empty
        choice = choice if choice != "" else DEFAULT_PROFILE

        try:
            self._profile_setter.set_profile(choice)
        except ProfileNotExistError:
            _ = bot.answer_callback_query(
                callback_query_id=call.id,
                text=f"⚠️ Profile {choice} is not exist",
            )
            raise
        except ProfileListError as err:
            if chat_id is not None:
                raise handle_unexpected_exception(bot, chat_id, "⚠️ Can't get tasks", err) from err

            _ = bot.answer_callback_query(
                callback_query_id=call.id,
                text="⚠️ Can't get profile list",
            )
            raise

        _ = bot.answer_callback_query(
            callback_query_id=call.id,
            text=f"👤 Coosen profile: {
                choice if choice is not DEFAULT_PROFILE else DEFAULT_PROFILE_STRING_NAME
            }",
        )

        if chat_id is None or message_id is None:
            return

        _ = bot.delete_message(
            chat_id=chat_id,
            message_id=message_id,
        )


def resolve_message_id(q: telebot_types.CallbackQuery) -> int | None:
    if not isinstance(q.message, telebot_types.MaybeInaccessibleMessage):
        return None

    if not isinstance(q.message.id, int):
        return None

    return q.message.id


def resolve_chat_id(q: telebot_types.CallbackQuery) -> int | None:
    if not isinstance(q.message, telebot_types.MaybeInaccessibleMessage):
        return None

    return q.message.chat.id


def profile_to_button(profile: Profile) -> telebot_types.InlineKeyboardButton:
    profile_name = profile.name if profile.name is not DEFAULT_PROFILE else "default"

    profile_callback_data = f"{BUTTON_PREFIX}:"
    if profile.name is not DEFAULT_PROFILE:
        profile_callback_data += profile.name

    return telebot_types.InlineKeyboardButton(
        text=profile_name,
        callback_data=profile_callback_data,
    )
