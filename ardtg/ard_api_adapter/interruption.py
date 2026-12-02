from typing import TYPE_CHECKING, override

from ardtg.ard_api.api.chat import interrupt_chat
from ardtg.domain.error import AgentAPIError
from ardtg.domain.interruption import Interruptor

if TYPE_CHECKING:
    import logging

    from ardtg.ard_api import Client
    from ardtg.domain.session import SessionID


class AgentAPIInterruptionAdapter(Interruptor):
    _client: Client

    def __init__(
        self,
        client: Client,
        logger: logging.Logger,
    ) -> None:
        super().__init__(logger)
        self._client = client

    @override
    def _call_interruption(self, session_id: SessionID) -> None:
        try:
            _ = interrupt_chat.sync_detailed(
                session=session_id,
                client=self._client,
            )
        except Exception as err:
            raise AgentAPIError(f"interruption request: {err}") from err
