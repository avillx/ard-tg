from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.profile_patch import ProfilePatch
from ...types import Response


def _get_kwargs(
    id: str,
    *,
    body: ProfilePatch,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/profile/{id}".format(id=quote(str(id), safe="")),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Any | Error | None:
    if response.status_code == 200:
        response_200 = cast("Any", None)
        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Any | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: ProfilePatch,
) -> Response[Any | Error]:
    """Save a profile patch

     Creates or replaces the profile patch for the ID given in the path.
    Only supplied fields change the resulting profile. The ID `default` is
    reserved and cannot be saved; use `base` to customise the base profile
    shared by all profiles.

    Args:
        id (str):
        body (ProfilePatch): A partial profile definition. Only supplied fields override the base
            profile when the patch is applied. `system_prompt` is appended to the
            base prompt and `tool_servers` are merged without duplicates.
             Example: {'model': 'gpt-4', 'has_memory': True, 'description': 'General assistant',
            'tool_servers': ['filesystem']}.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        id=id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: ProfilePatch,
) -> Any | Error | None:
    """Save a profile patch

     Creates or replaces the profile patch for the ID given in the path.
    Only supplied fields change the resulting profile. The ID `default` is
    reserved and cannot be saved; use `base` to customise the base profile
    shared by all profiles.

    Args:
        id (str):
        body (ProfilePatch): A partial profile definition. Only supplied fields override the base
            profile when the patch is applied. `system_prompt` is appended to the
            base prompt and `tool_servers` are merged without duplicates.
             Example: {'model': 'gpt-4', 'has_memory': True, 'description': 'General assistant',
            'tool_servers': ['filesystem']}.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        id=id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: ProfilePatch,
) -> Response[Any | Error]:
    """Save a profile patch

     Creates or replaces the profile patch for the ID given in the path.
    Only supplied fields change the resulting profile. The ID `default` is
    reserved and cannot be saved; use `base` to customise the base profile
    shared by all profiles.

    Args:
        id (str):
        body (ProfilePatch): A partial profile definition. Only supplied fields override the base
            profile when the patch is applied. `system_prompt` is appended to the
            base prompt and `tool_servers` are merged without duplicates.
             Example: {'model': 'gpt-4', 'has_memory': True, 'description': 'General assistant',
            'tool_servers': ['filesystem']}.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        id=id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: ProfilePatch,
) -> Any | Error | None:
    """Save a profile patch

     Creates or replaces the profile patch for the ID given in the path.
    Only supplied fields change the resulting profile. The ID `default` is
    reserved and cannot be saved; use `base` to customise the base profile
    shared by all profiles.

    Args:
        id (str):
        body (ProfilePatch): A partial profile definition. Only supplied fields override the base
            profile when the patch is applied. `system_prompt` is appended to the
            base prompt and `tool_servers` are merged without duplicates.
             Example: {'model': 'gpt-4', 'has_memory': True, 'description': 'General assistant',
            'tool_servers': ['filesystem']}.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            id=id,
            client=client,
            body=body,
        )
    ).parsed
