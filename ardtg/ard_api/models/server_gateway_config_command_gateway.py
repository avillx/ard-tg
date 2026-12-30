from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Self, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.server_gateway_config_command_gateway_env import (
        ServerGatewayConfigCommandGatewayEnv,
    )


T = TypeVar("T", bound="ServerGatewayConfigCommandGateway")


@_attrs_define
class ServerGatewayConfigCommandGateway:
    """Spawn a local MCP server process.

    Example:
        {'command': 'npx', 'args': ['-y', 'mcp-server-weather']}

    Attributes:
        command (str):
        args (list[str] | Unset):
        env (ServerGatewayConfigCommandGatewayEnv | Unset):
    """

    command: str
    args: list[str] | Unset = UNSET
    env: ServerGatewayConfigCommandGatewayEnv | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        command = self.command

        args: list[str] | Unset = UNSET
        if not isinstance(self.args, Unset):
            args = self.args

        env: dict[str, Any] | Unset = UNSET
        if not isinstance(self.env, Unset):
            env = self.env.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "command": command,
            }
        )
        if args is not UNSET:
            field_dict["args"] = args
        if env is not UNSET:
            field_dict["env"] = env

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        from ..models.server_gateway_config_command_gateway_env import (
            ServerGatewayConfigCommandGatewayEnv,
        )

        d = dict(src_dict)
        command = d.pop("command")

        args = cast("list[str]", d.pop("args", UNSET))

        _env = d.pop("env", UNSET)
        env: ServerGatewayConfigCommandGatewayEnv | Unset
        if isinstance(_env, Unset):
            env = UNSET
        else:
            env = ServerGatewayConfigCommandGatewayEnv.from_dict(_env)

        server_gateway_config_command_gateway = cls(
            command=command,
            args=args,
            env=env,
        )

        server_gateway_config_command_gateway.additional_properties = d
        return server_gateway_config_command_gateway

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
