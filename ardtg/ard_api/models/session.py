from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Self, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.message import Message
    from ..models.session_extras import SessionExtras


T = TypeVar("T", bound="Session")


@_attrs_define
class Session:
    """A session represents a conversation.
    It contains the message history, token usage, and timestamps.

    Example:
            {'session_id': 'sess_abc123', 'input_tokens': 1200, 'output_tokens': 340, 'created_at': '2025-01-01T10:00:00Z',
                'updated_at': '2025-01-02T11:30:00Z', 'messages': [{'role': 'user', 'content': [{'text': 'Hello!', 'image_url':
                ''}]}]}

    Attributes:
            session_id (str):  Example: sess_abc123.
            input_tokens (int):
            output_tokens (int):
            created_at (datetime.datetime):
            updated_at (datetime.datetime):
            messages (list[Message]):
            extras (SessionExtras | Unset):
            error (str | Unset):
    """

    session_id: str
    input_tokens: int
    output_tokens: int
    created_at: datetime.datetime
    updated_at: datetime.datetime
    messages: list[Message]
    extras: SessionExtras | Unset = UNSET
    error: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        session_id = self.session_id

        input_tokens = self.input_tokens

        output_tokens = self.output_tokens

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        messages = []
        for messages_item_data in self.messages:
            messages_item = messages_item_data.to_dict()
            messages.append(messages_item)

        extras: dict[str, Any] | Unset = UNSET
        if not isinstance(self.extras, Unset):
            extras = self.extras.to_dict()

        error = self.error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "session_id": session_id,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "created_at": created_at,
                "updated_at": updated_at,
                "messages": messages,
            }
        )
        if extras is not UNSET:
            field_dict["extras"] = extras
        if error is not UNSET:
            field_dict["error"] = error

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        from ..models.message import Message  # noqa: PLC0415
        from ..models.session_extras import SessionExtras  # noqa: PLC0415

        d = dict(src_dict)
        session_id = d.pop("session_id")

        input_tokens = d.pop("input_tokens")

        output_tokens = d.pop("output_tokens")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        messages = []
        _messages = d.pop("messages")
        for messages_item_data in _messages:
            messages_item = Message.from_dict(messages_item_data)

            messages.append(messages_item)

        _extras = d.pop("extras", UNSET)
        extras: SessionExtras | Unset
        if isinstance(_extras, Unset):
            extras = UNSET
        else:
            extras = SessionExtras.from_dict(_extras)

        error = d.pop("error", UNSET)

        session = cls(
            session_id=session_id,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            created_at=created_at,
            updated_at=updated_at,
            messages=messages,
            extras=extras,
            error=error,
        )

        session.additional_properties = d
        return session

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
