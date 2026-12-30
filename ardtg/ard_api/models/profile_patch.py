from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Self, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ProfilePatch")


@_attrs_define
class ProfilePatch:
    """A partial profile definition. Only supplied fields override the base
    profile when the patch is applied. `system_prompt` is appended to the
    base prompt and `tool_servers` are merged without duplicates.

    Example:
            {'model': 'gpt-4', 'has_memory': True, 'description': 'General assistant', 'tool_servers': ['filesystem']}

    Attributes:
            model (None | str | Unset):
            has_memory (bool | None | Unset):
            description (None | str | Unset):
            tool_servers (list[str] | Unset):
            system_prompt (None | str | Unset):
    """

    model: str | Unset | None = UNSET
    has_memory: bool | Unset | None = UNSET
    description: str | Unset | None = UNSET
    tool_servers: list[str] | Unset = UNSET
    system_prompt: str | Unset | None = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        model: str | Unset | None
        if isinstance(self.model, Unset):
            model = UNSET
        else:
            model = self.model

        has_memory: bool | Unset | None
        if isinstance(self.has_memory, Unset):
            has_memory = UNSET
        else:
            has_memory = self.has_memory

        description: str | Unset | None
        if isinstance(self.description, Unset):
            description = UNSET
        else:
            description = self.description

        tool_servers: list[str] | Unset = UNSET
        if not isinstance(self.tool_servers, Unset):
            tool_servers = self.tool_servers

        system_prompt: str | Unset | None
        if isinstance(self.system_prompt, Unset):
            system_prompt = UNSET
        else:
            system_prompt = self.system_prompt

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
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

        def _parse_model(data: object) -> str | Unset | None:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast("None | str | Unset", data)

        model = _parse_model(d.pop("model", UNSET))

        def _parse_has_memory(data: object) -> bool | Unset | None:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast("bool | None | Unset", data)

        has_memory = _parse_has_memory(d.pop("has_memory", UNSET))

        def _parse_description(data: object) -> str | Unset | None:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast("None | str | Unset", data)

        description = _parse_description(d.pop("description", UNSET))

        tool_servers = cast("list[str]", d.pop("tool_servers", UNSET))

        def _parse_system_prompt(data: object) -> str | Unset | None:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast("None | str | Unset", data)

        system_prompt = _parse_system_prompt(d.pop("system_prompt", UNSET))

        profile_patch = cls(
            model=model,
            has_memory=has_memory,
            description=description,
            tool_servers=tool_servers,
            system_prompt=system_prompt,
        )

        profile_patch.additional_properties = d
        return profile_patch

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
