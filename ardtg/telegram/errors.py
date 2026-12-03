from typing import TYPE_CHECKING

from ardtg.domain.error import AgentConnectionError, ARDTGError, has_exception_in_chain

if TYPE_CHECKING:
    import telebot


class TelegramHandlerError(ARDTGError):
    def __init__(self, exception: Exception) -> None:
        super().__init__("Telegram handler exception:", str(exception))


class TelegramUserIsNotNotifiedError(ARDTGError):
    def __init__(self, send_err: Exception, exception: Exception) -> None:
        super().__init__(
            "Telegram handler get exception and can't send user a messsage.",
            str(send_err),
            str(exception),
        )


def handle_unexpected_exception(
    bot: telebot.TeleBot,
    chat_id: int,
    user_message: str,
    exception: Exception,
) -> Exception:
    """Class to handle real errors. Not buisness logic.

    Class ensure. Connection error presistence and send user a decriptive message
    Also that helper wraps exceptino to TelegramHandlerError or TelegramUserIsNotNotifiedError
    if error explanation is not sended to user.
    """
    if has_exception_in_chain(exception, AgentConnectionError):
        return try_notify_user(bot, chat_id, "⚠️ Agent unreachible", exception)

    return try_notify_user(bot, chat_id, user_message, exception)


def try_notify_user(
    bot: telebot.TeleBot,
    chat_id: int,
    user_message: str,
    unexpected_err: Exception,
) -> Exception:
    try:
        _ = bot.send_message(chat_id, user_message)
    except Exception as send_err:  # noqa: BLE001
        return TelegramUserIsNotNotifiedError(unexpected_err, send_err)
    return TelegramHandlerError(unexpected_err)


def get_error_message(errs: dict[type, str], err: Exception) -> str:
    """Find message in err-message map by Exception type


    Suits for cases when you has some other method to send error for user
    e.g. rich_message or callback query. And you want to get message from a err-message map
    guarantee '⚠️ Unexpected error' message if error message is not found

    catch AgentConnetionError exception separately
    """
    error_message: str = "⚠️ Unexpected error"
    if has_exception_in_chain(err, AgentConnectionError):
        error_message = "⚠️ Has no connection with agent"
    else:
        lookup_result = lookup_error_message(errs, err)
        if lookup_result is not None:
            error_message = lookup_result

    return error_message


def lookup_error_message(errs: dict[type, str], exc: Exception) -> str | None:
    for cls in type(exc).__mro__:
        if cls in errs:
            return errs[cls]
    return None
