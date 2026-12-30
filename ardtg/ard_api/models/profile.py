from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Self, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="Profile")


@_attrs_define
class Profile:
    """An assembled profile: the default base profile with the user `base` patch
    applied, and then the profile's own patch applied.

    Example:
            {'id': 'assistant', 'model': 'gpt-4', 'has_memory': True, 'description': 'General assistant', 'tool_servers':
                ['filesystem']}

    Attributes:
            id (str | Unset): ID of the assembled profile.
            model (str | Unset): Model identifier. Empty string means any/default model.
            has_memory (bool | Unset): Whether memory is enabled.
            description (str | Unset):
            tool_servers (list[str] | Unset): Allowed tool server names.
            system_prompt (str | Unset): Assembled system prompt.
    """

    id: str | Unset = UNSET
    model: str | Unset = UNSET
    has_memory: bool | Unset = UNSET
    description: str | Unset = UNSET
    tool_servers: list[str] | Unset = UNSET
    system_prompt: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        model = self.model

        has_memory = self.has_memory

        description = self.description

        tool_servers: list[str] | Unset = UNSET
        if not isinstance(self.tool_servers, Unset):
            tool_servers = self.tool_servers

        system_prompt = self.system_prompt

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if id is not UNSET:
            field_dict["id"] = id
        if model is not UNSET:
            field_dict["model"] = model
        if has_memory is not UNSET:
            field_dict["has_memory"] = has_memory
        if description is not UNSET:
            field_dict["description"] = description
        if tool_servers is not UNSET:
            field_dict["tool_servers"] = tool_servers
        if system_prompt is not UNSET:
            field_dict["system_prompt"] = system_prompt

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        id = d.pop("id", UNSET)

        model = d.pop("model", UNSET)

        has_memory = d.pop("has_memory", UNSET)

        description = d.pop("description", UNSET)

        tool_servers = cast("list[str]", d.pop("tool_servers", UNSET))

        system_prompt = d.pop("system_prompt", UNSET)

        profile = cls(
            id=id,
            model=model,
            has_memory=has_memory,
            description=description,
            tool_servers=tool_servers,
            system_prompt=system_prompt,
        )

        profile.additional_properties = d
        return profile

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
