class ARDTGError(Exception):
    """Base exception class from which all Litestar exceptions inherit."""

    origin: str

    def __init__(self, origin: str, *args: str) -> None:
        """Initialize ``ARDTGException``.

        Args:
            origin: source of exception.
            *args: args are converted to :class:`str` before passing to :class:`Exception`
        """
        self.origin = origin
        super().__init__(*args)

    def __repr__(self) -> str:
        return f"{self.__class__.__name__} - {self.origin}"

    def __str__(self) -> str:
        return " ".join((self.origin, *self.args)).strip()


class ARDTGBuisnessLogicError(Exception):
    """Gateway logic error non critical"""


class AgentAPIError(ARDTGError):
    """Agent API return wrong resonse."""

    def __init__(self, cause: str) -> None:
        super().__init__("Agent API error:", cause)


class AgentConnectionError(ARDTGError):
    """Agent Unreachible"""

    def __init__(self, exception: Exception) -> None:
        super().__init__("Agent API unreachible:", str(exception))


MAX_CHAIN_DEPTH = 20


def has_exception_in_chain(exc: BaseException | None, exc_type: type[BaseException]) -> bool:
    for _ in range(MAX_CHAIN_DEPTH):
        if exc is None:
            return False
        if isinstance(exc, exc_type):
            return True
        exc = exc.__cause__ or exc.__context__
    return False
