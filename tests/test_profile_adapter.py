import httpx2

from ardtg.ard_api import Client
from ardtg.ard_api_adapter.profile import AgentAPIProfileAdapter


def _client(payload: str) -> Client:
    def handler(_: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200, text=payload)

    return Client(
        base_url="http://agent.test",
        httpx_args={"transport": httpx2.MockTransport(handler)},
    )


def test_load_profiles_when_profile_has_no_model() -> None:
    """Agent omits empty fields (`omitempty`) from profile DTOs.

    The built-in `default` profile has no model, so `model` is missing
    from the response and bindings must not treat it as required.
    """
    adapter = AgentAPIProfileAdapter(
        agent_client=_client(
            '{"default": {"description": "Agent"}, '
            '"coder": {"model": "gpt-4", "description": "Coding"}}'
        )
    )

    profiles = adapter.load_profiles()

    assert [p.name for p in profiles] == ["default", "coder"]
    assert [p.description for p in profiles] == ["Agent", "Coding"]


def test_load_profiles_when_profile_is_empty() -> None:
    adapter = AgentAPIProfileAdapter(agent_client=_client('{"default": {}}'))

    profiles = adapter.load_profiles()

    assert len(profiles) == 1
    assert profiles[0].name == "default"
    assert profiles[0].description == ""
