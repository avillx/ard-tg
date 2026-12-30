from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Self, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="TaskPatch")


@_attrs_define
class TaskPatch:
    """Partial update for a task. Only supplied fields are updated.

    Example:
        {'schedule': '0 10 * * *'}

    Attributes:
        name (None | str | Unset):  Example: daily_report.
        description (None | str | Unset):
        profile (None | str | Unset):
        schedule (None | str | Unset):
        request (None | str | Unset):
        oneshot (bool | None | Unset):
    """

    name: str | Unset | None = UNSET
    description: str | Unset | None = UNSET
    profile: str | Unset | None = UNSET
    schedule: str | Unset | None = UNSET
    request: str | Unset | None = UNSET
    oneshot: bool | Unset | None = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name: str | Unset | None
        if isinstance(self.name, Unset):
            name = UNSET
        else:
            name = self.name

        description: str | Unset | None
        if isinstance(self.description, Unset):
            description = UNSET
        else:
            description = self.description

        profile: str | Unset | None
        if isinstance(self.profile, Unset):
            profile = UNSET
        else:
            profile = self.profile

        schedule: str | Unset | None
        if isinstance(self.schedule, Unset):
            schedule = UNSET
        else:
            schedule = self.schedule

        request: str | Unset | None
        if isinstance(self.request, Unset):
            request = UNSET
        else:
            request = self.request

        oneshot: bool | Unset | None
        if isinstance(self.oneshot, Unset):
            oneshot = UNSET
        else:
            oneshot = self.oneshot

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if description is not UNSET:
            field_dict["description"] = description
        if profile is not UNSET:
            field_dict["profile"] = profile
        if schedule is not UNSET:
            field_dict["schedule"] = schedule
        if request is not UNSET:
            field_dict["request"] = request
        if oneshot is not UNSET:
            field_dict["oneshot"] = oneshot

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)

        def _parse_name(data: object) -> str | Unset | None:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast("None | str | Unset", data)

        name = _parse_name(d.pop("name", UNSET))

        def _parse_description(data: object) -> str | Unset | None:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast("None | str | Unset", data)

        description = _parse_description(d.pop("description", UNSET))

        def _parse_profile(data: object) -> str | Unset | None:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast("None | str | Unset", data)

        profile = _parse_profile(d.pop("profile", UNSET))

        def _parse_schedule(data: object) -> str | Unset | None:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast("None | str | Unset", data)

        schedule = _parse_schedule(d.pop("schedule", UNSET))

        def _parse_request(data: object) -> str | Unset | None:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast("None | str | Unset", data)

        request = _parse_request(d.pop("request", UNSET))

        def _parse_oneshot(data: object) -> bool | Unset | None:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast("bool | None | Unset", data)

        oneshot = _parse_oneshot(d.pop("oneshot", UNSET))

        task_patch = cls(
            name=name,
            description=description,
            profile=profile,
            schedule=schedule,
            request=request,
            oneshot=oneshot,
        )

        task_patch.additional_properties = d
        return task_patch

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
