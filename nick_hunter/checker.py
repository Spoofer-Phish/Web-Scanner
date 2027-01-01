import asyncio
import enum
import json
import re
from collections.abc import AsyncIterator
from pathlib import Path
from urllib import parse

import httpx

PATH = Path(__file__).parent / "sites.json"
LIMIT = 20
ATTEMPTS = 2


class Status(enum.StrEnum):
    """Possible results of checking a site."""

    FOUND = "found"
    NOT_FOUND = "not_found"
    BLOCKED = "blocked"
    ERROR = "error"
    SKIPPED = "skipped"


def read_sites(sites_path: Path) -> list[dict]:
    """Read the site list from a JSON file."""
    with sites_path.open("r", encoding="utf-8") as file:
        return json.load(file)


def build_url(site: dict, nick: str) -> str:
    """Build the URL to check for the given site and nick."""
    if site["check_url"]:
        nick = parse.quote(nick, safe="")  # Replace special characters in string
        return site["check_url"].replace("{nick}", nick)
    else:
        return build_profile_url(site, nick)


def build_profile_url(site: dict, nick: str) -> str:
    """Build the profile URL for the given site and nick."""
    nick = parse.quote(nick, safe="")  # Replace special characters in string
    return site["profile_url"].replace("{nick}", nick)


async def check_sites(
    sites: list[dict], nick: str
) -> AsyncIterator[tuple[dict, Status]]:
    """Check all sites at once and yield each site with its result when ready."""
    sem = asyncio.Semaphore(LIMIT)
    async with httpx.AsyncClient() as client:
        tasks = {
            asyncio.create_task(check_site(client, site, nick, sem)): site
            for site in sites
        }
        async for task in asyncio.as_completed(tasks):
            yield tasks[task], await task


async def check_site(
    client: httpx.AsyncClient, site: dict, nick: str, semaphore: asyncio.Semaphore
) -> Status:
    """Check one site and return the status of the account."""

    if (nick_regex := site.get("nick_regex")) and not re.fullmatch(nick_regex, nick):
        return Status.SKIPPED

    site_url = build_url(site, nick)
    headers = {"user-agent": "nick-hunter/0.1"}

    for _ in range(ATTEMPTS):
        try:
            async with semaphore:
                response = await client.get(site_url, headers=headers, timeout=10)
                break
        except httpx.RequestError:
            pass
    else:
        return Status.ERROR

    if (
        response.status_code in [httpx.codes.FORBIDDEN, httpx.codes.TOO_MANY_REQUESTS]
        or response.headers.get("cf-mitigated") == "challenge"
    ):
        return Status.BLOCKED

    if site["detect"]["type"] == "text":
        found_text = site["detect"]["found"]
        if response.status_code == httpx.codes.OK and found_text in response.text:
            return Status.FOUND
        elif response.status_code == httpx.codes.OK:
            return Status.NOT_FOUND
        else:
            return Status.ERROR

    if response.status_code == httpx.codes.OK:
        return Status.FOUND
    elif response.status_code in site["detect"]["not_found"]:
        return Status.NOT_FOUND
    else:
        return Status.ERROR


if __name__ == "__main__":
    print("Number of sites:", len(read_sites(PATH)))
