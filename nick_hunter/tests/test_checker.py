import asyncio

import httpx
import respx

from checker import (
    ATTEMPTS,
    LIMIT,
    PATH,
    Status,
    build_profile_url,
    build_url,
    check_sites,
    read_sites,
)

NICK = "John"
EXAMPLE_SITE = {
    "check_url": "https://api.example.com/{nick}",
    "profile_url": "https://example.com/{nick}",
    "detect": {"type": "status", "not_found": [404]},
}

TEXT_SITE = {**EXAMPLE_SITE, "detect": {"type": "text", "found": '"username"'}}


async def collect(sites):
    return [pair async for pair in check_sites(sites, NICK)]


def run_check(site):
    _, result = asyncio.run(collect([site]))[0]
    return result


def test_read_sites_returns_list():
    number_of_elements = 5
    list_sites = read_sites(PATH)

    assert isinstance(list_sites, list)
    assert isinstance(list_sites[0], dict)
    assert len(list_sites) >= number_of_elements


def test_first_site_is_github():
    list_sites = read_sites(PATH)

    assert list_sites[0]["name"] == "GitHub"


def test_build_url_inserts_nick():
    url = build_url(EXAMPLE_SITE, NICK)
    assert url == f"https://api.example.com/{NICK}"


def test_build_url_escapes_special_characters():
    nick = "a/b c"
    special_characters = "a%2Fb%20c"
    url = build_url(EXAMPLE_SITE, nick)
    assert url == f"https://api.example.com/{special_characters}"


def test_build_url_uses_profile_url_when_check_url_is_null():
    site = {"check_url": None, "profile_url": "https://example.com/{nick}"}

    url = build_url(site, NICK)
    assert url == f"https://example.com/{NICK}"


def test_build_profile_url_inserts_nick():
    url = build_profile_url(EXAMPLE_SITE, NICK)
    assert url == "https://example.com/John"


@respx.mock
def test_check_site_returns_found_for_200():
    url = build_url(EXAMPLE_SITE, NICK)
    respx.get(url).respond(200)

    assert run_check(EXAMPLE_SITE) is Status.FOUND


@respx.mock
def test_check_site_returns_not_found_for_404():
    url = build_url(EXAMPLE_SITE, NICK)
    respx.get(url).respond(404)

    assert run_check(EXAMPLE_SITE) is Status.NOT_FOUND


@respx.mock
def test_check_site_returns_error_for_500():
    url = build_url(EXAMPLE_SITE, NICK)
    respx.get(url).respond(500)

    assert run_check(EXAMPLE_SITE) is Status.ERROR


@respx.mock
def test_check_site_uses_not_found_codes_from_site():
    site = {**EXAMPLE_SITE, "detect": {"type": "status", "not_found": [400]}}
    respx.get(f"https://api.example.com/{NICK}").respond(400)

    assert run_check(site) is Status.NOT_FOUND


@respx.mock
def test_check_site_text_returns_found_when_present():
    respx.get(f"https://api.example.com/{NICK}").respond(
        200, text='[{"username": "John"}]'
    )

    assert run_check(TEXT_SITE) is Status.FOUND


@respx.mock
def test_check_site_text_returns_not_found_when_missing():
    respx.get(f"https://api.example.com/{NICK}").respond(200, text="[]")

    assert run_check(TEXT_SITE) is Status.NOT_FOUND


@respx.mock
def test_check_site_text_returns_error_for_500():
    respx.get(f"https://api.example.com/{NICK}").respond(
        500, text='[{"username": "John"}]'
    )

    assert run_check(TEXT_SITE) is Status.ERROR


@respx.mock
def test_check_site_returns_error_on_timeout():
    respx.get(f"https://api.example.com/{NICK}").mock(side_effect=httpx.ConnectTimeout)

    assert run_check(TEXT_SITE) is Status.ERROR


@respx.mock
def test_check_site_returns_error_on_connection_error():
    respx.get(f"https://api.example.com/{NICK}").mock(side_effect=httpx.ConnectError)

    assert run_check(TEXT_SITE) is Status.ERROR


@respx.mock
def test_check_sites_returns_site_with_result():
    sites = [
        {**EXAMPLE_SITE, "check_url": "https://a.com/{nick}"},
        {**EXAMPLE_SITE, "check_url": "https://b.com/{nick}"},
        {**EXAMPLE_SITE, "check_url": "https://c.com/{nick}"},
    ]
    respx.get(f"https://a.com/{NICK}").respond(200)
    respx.get(f"https://b.com/{NICK}").respond(404)
    respx.get(f"https://c.com/{NICK}").respond(500)

    pairs = asyncio.run(collect(sites))

    assert {site["check_url"]: result for site, result in pairs} == {
        "https://a.com/{nick}": Status.FOUND,
        "https://b.com/{nick}": Status.NOT_FOUND,
        "https://c.com/{nick}": Status.ERROR,
    }


@respx.mock
def test_check_sites_yields_fastest_first():
    async def slow(request):
        await asyncio.sleep(0.2)
        return httpx.Response(200)

    slow_site = {**EXAMPLE_SITE, "check_url": "https://a.com/{nick}"}
    fast_site = {**EXAMPLE_SITE, "check_url": "https://b.com/{nick}"}
    respx.get(f"https://a.com/{NICK}").mock(side_effect=slow)
    respx.get(f"https://b.com/{NICK}").respond(200)

    pairs = asyncio.run(collect([slow_site, fast_site]))

    assert [site for site, _ in pairs] == [fast_site, slow_site]


@respx.mock
def test_check_sites_respects_limit():
    active = 0
    most_active = 0

    async def slow(request):
        nonlocal active, most_active
        active += 1
        most_active = max(most_active, active)
        await asyncio.sleep(0.05)
        active -= 1
        return httpx.Response(200)

    respx.route().mock(side_effect=slow)

    asyncio.run(collect([EXAMPLE_SITE] * (LIMIT * 2)))

    assert most_active == LIMIT


@respx.mock
def test_check_site_retries_after_connection_error():
    respx.get(f"https://api.example.com/{NICK}").mock(
        side_effect=[httpx.ConnectError, httpx.Response(200)]
    )

    assert run_check(EXAMPLE_SITE) is Status.FOUND


@respx.mock
def test_check_site_gives_up_after_all_attempts():
    route = respx.get(f"https://api.example.com/{NICK}").mock(
        side_effect=httpx.ConnectError
    )

    assert run_check(EXAMPLE_SITE) is Status.ERROR
    assert route.call_count == ATTEMPTS


@respx.mock
def test_check_site_returns_blocked_for_403():
    url = build_url(EXAMPLE_SITE, NICK)
    respx.get(url).respond(403)

    assert run_check(EXAMPLE_SITE) is Status.BLOCKED


@respx.mock
def test_check_site_text_returns_blocked_for_403():
    url = build_url(TEXT_SITE, NICK)
    respx.get(url).respond(403)

    assert run_check(TEXT_SITE) is Status.BLOCKED


@respx.mock
def test_check_site_returns_blocked_for_captcha():
    url = build_url(EXAMPLE_SITE, NICK)
    respx.get(url).respond(200, headers={"cf-mitigated": "challenge"})

    assert run_check(EXAMPLE_SITE) is Status.BLOCKED


@respx.mock
def test_check_site_returns_blocked_for_429():
    url = build_url(EXAMPLE_SITE, NICK)
    route = respx.get(url).respond(429)

    assert run_check(EXAMPLE_SITE) is Status.BLOCKED
    assert route.call_count == 1


@respx.mock
def test_check_site_returns_skipped_when_nick_does_not_match():
    site = {**EXAMPLE_SITE, "nick_regex": "[0-9]+"}

    assert run_check(site) is Status.SKIPPED
    assert respx.calls.call_count == 0


@respx.mock
def test_check_site_returns_skipped_for_partial_match():
    site = {**EXAMPLE_SITE, "nick_regex": "Jo"}

    assert run_check(site) is Status.SKIPPED
    assert respx.calls.call_count == 0


@respx.mock
def test_check_site_checks_site_when_nick_matches():
    site = {**EXAMPLE_SITE, "nick_regex": "[A-Za-z]+"}
    url = build_url(site, NICK)

    respx.get(url).respond(200)

    assert run_check(site) is Status.FOUND
