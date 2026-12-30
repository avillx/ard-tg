from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Self, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="TaskConfig")


@_attrs_define
class TaskConfig:
    """Configuration for a periodic autonomous task.
    Tasks are executed on a cron schedule and send requests to a single profile.

    Example:
            {'name': 'daily_report', 'description': 'Generate the daily report', 'profile': 'assistant', 'schedule': '0 9 *
                * 1', 'request': "Summarize yesterday's activity", 'oneshot': False}

    Attributes:
            name (str):  Example: daily_report.
            description (str):
            profile (str): ID of the profile that receives the task.
            schedule (str): 5-field cron expression (minute hour day-of-month month day-of-week), e.g. `0 9 * * 1`. Example:
                0 9 * * 1.
            request (str): The task request text.
            oneshot (bool | Unset): Whether the task runs only once.
    """

    name: str
    description: str
    profile: str
    schedule: str
    request: str
    oneshot: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        description = self.description

        profile = self.profile

        schedule = self.schedule

        request = self.request

        oneshot = self.oneshot

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "description": description,
                "profile": profile,
                "schedule": schedule,
                "request": request,
            }
        )
        if oneshot is not UNSET:
            field_dict["oneshot"] = oneshot

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        name = d.pop("name")

        description = d.pop("description")

        profile = d.pop("profile")

        schedule = d.pop("schedule")

        request = d.pop("request")

        oneshot = d.pop("oneshot", UNSET)

        task_config = cls(
            name=name,
            description=description,
            profile=profile,
            schedule=schedule,
            request=request,
            oneshot=oneshot,
        )

        task_config.additional_properties = d
        return task_config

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
