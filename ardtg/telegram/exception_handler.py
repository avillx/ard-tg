from typing import override

from telebot import ExceptionHandler


class TelebotExceptionHandler(ExceptionHandler):
    """Class for drop exceptions while Polling"""

    def __init__(self) -> None:
        pass

    @override
    def handle(self, exception: Exception) -> bool:
        return True
