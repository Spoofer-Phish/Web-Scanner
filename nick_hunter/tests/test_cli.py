import httpx
import respx
from typer.testing import CliRunner

from cli import app

runner = CliRunner()


@respx.mock
def test_valid_nick_is_printed():
    respx.route().respond(404)
    test_text = "ala123"
    result = runner.invoke(app, test_text)

    assert result.exit_code == 0
    assert test_text in result.output


def test_nick_with_space_is_rejected():
    test_text = ["ala 123"]
    result = runner.invoke(app, test_text)

    assert result.exit_code == 2


def test_too_long_nick_is_rejected():
    test_text = "a" * 51
    result = runner.invoke(app, test_text)

    assert result.exit_code == 2


@respx.mock
def test_nick_with_max_length_is_accepted():
    respx.route().respond(404)
    test_text = "a" * 50
    result = runner.invoke(app, test_text)

    assert result.exit_code == 0
    assert test_text in result.output


def test_missing_nick_shows_error():
    test_text = []
    result = runner.invoke(app, test_text)

    assert result.exit_code == 2


@respx.mock
def test_cli_shows_only_found_sites(monkeypatch):
    detect = {"type": "status", "not_found": [404]}
    sites = [
        {
            "enabled": True,
            "check_url": None,
            "profile_url": "https://a.com/{nick}",
            "detect": detect,
        },
        {
            "enabled": True,
            "check_url": None,
            "profile_url": "https://b.com/{nick}",
            "detect": detect,
        },
    ]
    monkeypatch.setattr("cli.read_sites", lambda path: sites)
    respx.get("https://a.com/John").respond(200)
    respx.get("https://b.com/John").respond(404)

    result = runner.invoke(app, ["John"])

    assert result.exit_code == 0
    assert "https://a.com/John" in result.output
    assert "https://b.com/John" not in result.output


@respx.mock
def test_cli_shows_count_of_every_status(monkeypatch):
    detect = {"type": "status", "not_found": [404]}
    sites = [
        {
            "enabled": True,
            "check_url": None,
            "profile_url": "https://a.com/{nick}",
            "detect": detect,
        },
        {
            "enabled": True,
            "check_url": None,
            "profile_url": "https://b.com/{nick}",
            "detect": detect,
        },
        {
            "enabled": True,
            "check_url": None,
            "profile_url": "https://c.com/{nick}",
            "detect": detect,
        },
        {
            "enabled": True,
            "check_url": None,
            "profile_url": "https://d.com/{nick}",
            "detect": detect,
        },
        {
            "enabled": True,
            "check_url": None,
            "profile_url": "https://e.com/{nick}",
            "detect": detect,
        },
        {
            "enabled": True,
            "check_url": None,
            "profile_url": "https://f.com/{nick}",
            "detect": detect,
            "nick_regex": "[0-9]+",
        },
    ]
    monkeypatch.setattr("cli.read_sites", lambda path: sites)
    respx.get("https://a.com/John").respond(200)
    respx.get("https://b.com/John").respond(500)
    respx.get("https://c.com/John").respond(404)
    respx.get("https://d.com/John").respond(200)
    respx.get("https://e.com/John").respond(403)

    result = runner.invoke(app, ["John"])

    assert result.exit_code == 0
    summary = "Found: 2, Not found: 1, Blocked: 1, Error: 1, Skipped: 1"
    assert summary in result.output


@respx.mock
def test_cli_continues_when_one_site_fails(monkeypatch):
    detect = {"type": "status", "not_found": [404]}
    sites = [
        {
            "enabled": True,
            "check_url": None,
            "profile_url": "https://a.com/{nick}",
            "detect": detect,
        },
        {
            "enabled": True,
            "check_url": None,
            "profile_url": "https://b.com/{nick}",
            "detect": detect,
        },
    ]
    monkeypatch.setattr("cli.read_sites", lambda path: sites)
    respx.get("https://a.com/John").mock(side_effect=httpx.ConnectError)
    respx.get("https://b.com/John").respond(200)

    result = runner.invoke(app, ["John"])

    assert result.exit_code == 0
    assert "https://a.com/John" not in result.output
    summary = "Found: 1, Not found: 0, Blocked: 0, Error: 1, Skipped: 0"
    assert summary in result.output


@respx.mock
def test_cli_skips_disabled_sites(monkeypatch):
    detect = {"type": "status", "not_found": [404]}
    sites = [
        {
            "enabled": True,
            "check_url": None,
            "profile_url": "https://a.com/{nick}",
            "detect": detect,
        },
        {
            "enabled": False,
            "check_url": None,
            "profile_url": "https://b.com/{nick}",
            "detect": detect,
        },
    ]
    monkeypatch.setattr("cli.read_sites", lambda path: sites)
    respx.get("https://a.com/John").respond(200)

    result = runner.invoke(app, ["John"])

    assert result.exit_code == 0
    assert "https://a.com/John" in result.output
    assert "https://b.com/John" not in result.output
    assert "Found: 1" in result.output
