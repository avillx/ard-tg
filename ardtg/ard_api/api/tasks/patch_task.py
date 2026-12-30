from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.task_patch import TaskPatch
from ...types import Response


def _get_kwargs(
    name: str,
    *,
    body: TaskPatch,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/task/{name}".format(name=quote(str(name), safe="")),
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

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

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
    name: str,
    *,
    client: AuthenticatedClient | Client,
    body: TaskPatch,
) -> Response[Any | Error]:
    """Patch a task

     Partially updates a task. Only the supplied fields are updated.
    A task exists only while it is scheduled: when its schedule stops the task
    is removed, and a oneshot task is deleted after it has run once.

    Args:
        name (str):
        body (TaskPatch): Partial update for a task. Only supplied fields are updated. Example:
            {'schedule': '0 10 * * *'}.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        name=name,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    name: str,
    *,
    client: AuthenticatedClient | Client,
    body: TaskPatch,
) -> Any | Error | None:
    """Patch a task

     Partially updates a task. Only the supplied fields are updated.
    A task exists only while it is scheduled: when its schedule stops the task
    is removed, and a oneshot task is deleted after it has run once.

    Args:
        name (str):
        body (TaskPatch): Partial update for a task. Only supplied fields are updated. Example:
            {'schedule': '0 10 * * *'}.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        name=name,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    name: str,
    *,
    client: AuthenticatedClient | Client,
    body: TaskPatch,
) -> Response[Any | Error]:
    """Patch a task

     Partially updates a task. Only the supplied fields are updated.
    A task exists only while it is scheduled: when its schedule stops the task
    is removed, and a oneshot task is deleted after it has run once.

    Args:
        name (str):
        body (TaskPatch): Partial update for a task. Only supplied fields are updated. Example:
            {'schedule': '0 10 * * *'}.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        name=name,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    name: str,
    *,
    client: AuthenticatedClient | Client,
    body: TaskPatch,
) -> Any | Error | None:
    """Patch a task

     Partially updates a task. Only the supplied fields are updated.
    A task exists only while it is scheduled: when its schedule stops the task
    is removed, and a oneshot task is deleted after it has run once.

    Args:
        name (str):
        body (TaskPatch): Partial update for a task. Only supplied fields are updated. Example:
            {'schedule': '0 10 * * *'}.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            name=name,
            client=client,
            body=body,
        )
    ).parsed
