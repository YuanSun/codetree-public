"""Unit tests for ObsidianClient. The HTTP layer is mocked; no Obsidian needed."""

from unittest.mock import MagicMock, patch

import pytest
import requests

from obsidian_operations import ObsidianClient, create_obsidian_client_from_env


def _response(json_body=None, status=200, content=b"x"):
    resp = MagicMock()
    resp.status_code = status
    resp.content = content
    resp.json.return_value = json_body
    resp.raise_for_status.return_value = None
    return resp


@pytest.fixture
def client():
    return ObsidianClient("https://127.0.0.1:27124/", "test-key", "/tmp/vault")


def test_base_url_trailing_slash_is_stripped(client):
    assert client.base_url == "https://127.0.0.1:27124"


def test_requests_carry_bearer_header_and_timeout(client):
    with patch("obsidian_operations.requests.request", return_value=_response({"files": []})) as req:
        client.list_files()
    kwargs = req.call_args.kwargs
    assert kwargs["headers"]["Authorization"] == "Bearer test-key"
    assert kwargs["timeout"] == 30
    assert kwargs["url"] == "https://127.0.0.1:27124/vault/"


def test_list_files_in_subfolder_builds_path(client):
    with patch("obsidian_operations.requests.request", return_value=_response({"files": ["a.md"]})) as req:
        assert client.list_files("projects") == ["a.md"]
    assert req.call_args.kwargs["url"].endswith("/vault/projects")


def test_empty_body_is_reported_as_success(client):
    with patch("obsidian_operations.requests.request", return_value=_response(status=204, content=b"")):
        assert client.delete_note("old.md") == {"success": True}


def test_create_note_posts_content(client):
    with patch("obsidian_operations.requests.request", return_value=_response({"ok": 1})) as req:
        client.create_note("inbox/idea.md", "# Idea")
    assert req.call_args.kwargs["method"] == "POST"
    assert req.call_args.kwargs["json"] == {"content": "# Idea"}


def test_http_errors_are_wrapped(client):
    with patch("obsidian_operations.requests.request", side_effect=requests.exceptions.ConnectionError("boom")):
        with pytest.raises(Exception, match="Obsidian API request failed"):
            client.get_vault_info()


def test_tls_verification_is_configurable(monkeypatch):
    monkeypatch.setenv("OBSIDIAN_VERIFY_TLS", "true")
    assert ObsidianClient("https://h", "k", "/v").verify_tls is True
    monkeypatch.delenv("OBSIDIAN_VERIFY_TLS")
    assert ObsidianClient("https://h", "k", "/v").verify_tls is False


def test_env_factory_requires_all_variables(monkeypatch):
    for name in ("OBSIDIAN_BASE_URL", "OBSIDIAN_API_KEY", "OBSIDIAN_VAULT_PATH"):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(ValueError, match="Missing required"):
        create_obsidian_client_from_env()


def test_env_factory_builds_client(monkeypatch):
    monkeypatch.setenv("OBSIDIAN_BASE_URL", "https://127.0.0.1:27124")
    monkeypatch.setenv("OBSIDIAN_API_KEY", "k")
    monkeypatch.setenv("OBSIDIAN_VAULT_PATH", "/v")
    assert isinstance(create_obsidian_client_from_env(), ObsidianClient)
