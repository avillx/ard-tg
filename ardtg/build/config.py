import urllib.parse as urlparse
from dataclasses import dataclass
from typing import TYPE_CHECKING

from telebot.util import validate_token

from ardtg.domain.error import ARDTGError
from ardtg.domain.session import DEFAULT_SESSION_TTL

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping


class ConfigError(ARDTGError):
    def __init__(self, *causes: str) -> None:
        super().__init__("Config:", *causes)


class ConfigTypeError(ConfigError, TypeError):
    def __init__(self, value_name: str, exception: Exception) -> None:
        super().__init__("wrong type.", value_name, str(exception))


class ConfigValidationError(ConfigError, ValueError):
    def __init__(self, value_name: str, cause: str) -> None:
        super().__init__("invalid value", value_name, cause)


class ConfigMissingRequiredValueError(ConfigError, ValueError):
    def __init__(self, value_name: str) -> None:
        super().__init__("missing required value.", value_name)


def _env_value[ValueT](
    name: str,
    caster: Callable[[str], ValueT],
    environ: Mapping[str, str],
) -> ValueT | None:
    """Read `name` from the environment and parse it, or return `default` when it is unset."""
    raw = environ.get(name)
    if raw is None:
        return None
    try:
        return caster(raw)
    except ValueError as err:
        raise ConfigTypeError(name, err) from err


def _env_allowed_chats_ids(environ: Mapping[str, str]) -> list[int]:
    allowed_chat_id_env = "ARDTG_ALLOWED_CHATS"
    allowed_chats = environ.get(allowed_chat_id_env)
    if allowed_chats is None or allowed_chats == "":
        return []

    casted_allowed_chats: list[int] = []
    try:
        casted_allowed_chats = [int(allowed_chats) for allowed_chats in allowed_chats.split(",")]
    except ValueError as err:
        raise ConfigTypeError(allowed_chat_id_env, err) from err

    return casted_allowed_chats


def _env_value_session_ttl(environ: Mapping[str, str]) -> float:
    ttl = _env_value("ARDTG_SESSION_LIFE_TIME", float, environ)
    return ttl if ttl is not None else DEFAULT_SESSION_TTL


def _optional_env(name: str, environ: Mapping[str, str]) -> str | None:
    value = environ.get(name)
    if value == "":
        return None
    return value


def _required_env(name: str, environ: Mapping[str, str]) -> str:
    value = environ.get(name)
    if value is None or value == "":
        raise ConfigMissingRequiredValueError(name)
    return value


def _validate_url(url: str) -> None:
    parsed = urlparse.urlparse(url)
    _ = parsed.port  # raise ValueError on invalid port

    if parsed.scheme not in ("http", "https"):
        raise ValueError("must start with http or https scheme")


def _requred_url(name: str, environ: Mapping[str, str]) -> str:
    url = _required_env(name, environ)
    try:
        _validate_url(url)
    except ValueError as err:
        raise ConfigValidationError(name, str(err)) from err
    return url


def _requred_tg_token(name: str, environ: Mapping[str, str]) -> str:
    token = _required_env(name, environ)
    try:
        _ = validate_token(token)
    except ValueError as err:
        raise ConfigValidationError(name, str(err)) from err
    return token


def _optional_url(name: str, environ: Mapping[str, str]) -> str | None:
    url = _optional_env(name, environ)
    if url is None:
        return None
    try:
        _validate_url(url)
    except ValueError as err:
        raise ConfigValidationError(name, str(err)) from err
    return url


@dataclass(frozen=True, slots=True)
class Config:
    telegram_token: str
    agent_url: str
    agent_datapath: str
    file_storage_path: str
    webhook_url: str | None
    sticker_pack: str | None
    notify_chat_id: int | None
    allowed_chats: list[int]
    session_life_time: float


def load_config(environ: Mapping[str, str]) -> Config:
    return Config(
        telegram_token=_requred_tg_token("ARDTG_TELEGRAM_TOKEN", environ),
        agent_url=_requred_url("ARDTG_AGENT_URL", environ),
        agent_datapath=_required_env("ARDTG_AGENT_DATAPATH", environ),
        file_storage_path=_required_env("ARDTG_FILESTORAGE_PATH", environ),
        webhook_url=_optional_url("ARDTG_WEBHOOK_URL", environ),
        sticker_pack=_optional_env("ARDTG_STICKER_PACK", environ),
        notify_chat_id=_env_value("ARDTG_NOTIFY_CHAT_ID", int, environ),
        allowed_chats=_env_allowed_chats_ids(environ),
        session_life_time=_env_value_session_ttl(environ),
    )
