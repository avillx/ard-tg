from typing import TYPE_CHECKING, Protocol, override

from telebot.formatting import format_text
from telebot.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InputRichMessage,
    MaybeInaccessibleMessage,
    Message,
)

from ardtg.domain.profile import (
    DEFAULT_PROFILE,
    ListProfileError,
    Profile,
    ProfileName,
    ProfileNotExistError,
)
from ardtg.telegram.service import CallBackQueryHandler, CommandPrompter, MessageHandler

if TYPE_CHECKING:
    import telebot

BUTTON_PREFIX = "profile"
_COMMAND = "profile"


class ProfileSetter(Protocol):
    def set_profile(self, profile_name: ProfileName) -> None: ...


class ProfileList(Protocol):
    def all_profiles(self) -> list[Profile]: ...


class ShowProfileHandler(MessageHandler, CommandPrompter):
    _profile_list: ProfileList

    def __init__(self, profile_list: ProfileList) -> None:
        self._profile_list = profile_list

    @override
    def command_prompt(self) -> tuple[str, str]:
        return _COMMAND, "👤 Show agent profiles"

    @override
    def register_on(self, bot: telebot.TeleBot) -> None:
        bot.register_message_handler(self.handle, commands=[_COMMAND], pass_bot=True)

    @override
    def handle(self, message: Message, bot: telebot.TeleBot) -> None:

        try:
            profiles = self._profile_list.all_profiles()
        except ListProfileError:
            _ = bot.send_message(message.chat.id, "⚠️ Agent error: can't get profiles")
            raise

        rich_message = InputRichMessage(markdown=self._built_message(profiles))

        _ = bot.send_rich_message(
            chat_id=message.chat.id,
            rich_message=rich_message,
            reply_markup=self._built_markup(profiles),
        )

    def _built_message(self, profiles: list[Profile]) -> str:
        return format_text(
            "### 👤 Agent profiles:",
            *[
                f"- **{p.name}**: {p.description}"
                for p in profiles
                if p.name is not DEFAULT_PROFILE
            ],
        )

    def _built_markup(self, profiles: list[Profile]) -> InlineKeyboardMarkup:
        return InlineKeyboardMarkup(
            row_width=1,
            inline_keyboard=[[profile_to_button(profile) for profile in profiles]],
        )


class SetProfileHandler(CallBackQueryHandler):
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

        def is_profile_callback(call: CallbackQuery) -> bool:
            if not isinstance(call.data, str):
                return False

            return call.data.startswith(BUTTON_PREFIX)

        bot.register_callback_query_handler(
            callback=self.handle,
            func=is_profile_callback,
            pass_bot=True,
        )

    @override
    def handle(self, call: CallbackQuery, bot: telebot.TeleBot) -> None:
        if not isinstance(call.data, str):
            raise TypeError("expected string in callbackdata")

        choice = call.data.split(":", 1)[1]

        try:
            self._profile_setter.set_profile(choice)
        except ListProfileError:
            _ = bot.answer_callback_query(
                callback_query_id=call.id,
                text="⚠️ Gateway error: can't get profile list",
            )
        except ProfileNotExistError:
            _ = bot.answer_callback_query(
                callback_query_id=call.id,
                text=f"⚠️ Profile is not exist: {choice}",
            )
            raise
        else:
            _ = bot.answer_callback_query(
                callback_query_id=call.id,
                text=f"👤 Coosen profile: {choice}",
            )

        chat_id = resolve_chat_id(call)
        message_id = resolve_message_id(call)
        if chat_id is None or message_id is None:
            return

        _ = bot.delete_message(
            chat_id=chat_id,
            message_id=message_id,
        )


def resolve_message_id(q: CallbackQuery) -> int | None:
    if not isinstance(q.message, MaybeInaccessibleMessage):
        return None

    if not isinstance(q.message.id, int):
        return None

    return q.message.id


def resolve_chat_id(q: CallbackQuery) -> int | None:
    if not isinstance(q.message, MaybeInaccessibleMessage):
        return None

    return q.message.chat.id


def profile_to_button(profile: Profile) -> InlineKeyboardButton:
    profile_name = profile.name if profile.name is not DEFAULT_PROFILE else "default"

    profile_callback_data = f"{BUTTON_PREFIX}:"
    if profile.name is not DEFAULT_PROFILE:
        profile_callback_data += profile.name

    return InlineKeyboardButton(
        text=profile_name,
        callback_data=profile_callback_data,
    )
