import asyncio
import re
from collections import Counter

import typer

from checker import PATH, Status, build_profile_url, check_sites, read_sites

app = typer.Typer()

PATTERN = r"[a-zA-Z0-9._-]{1,50}"


async def search(nick: str) -> None:
    """Print found profiles as soon as they are ready, then a summary."""
    sites = [site for site in read_sites(PATH) if site["enabled"]]

    counts = Counter()

    async for site, result in check_sites(sites, nick):
        if result == Status.FOUND:
            print(build_profile_url(site, nick))

        counts[result] += 1

    print(
        f"Done. Found: {counts[Status.FOUND]}, Not found: {counts[Status.NOT_FOUND]}, "
        f"Blocked: {counts[Status.BLOCKED]}, Error: {counts[Status.ERROR]}, "
        f"Skipped: {counts[Status.SKIPPED]}"
    )


@app.command()
def get_nick(nick: str) -> None:
    """Search sites for accounts with the given nick."""
    if re.fullmatch(PATTERN, nick):
        print(f"Searching sites with nickname: {nick}...")

        asyncio.run(search(nick))

    else:
        raise typer.BadParameter(
            "Use 1-50 characters: letters a-z, digits, dot, underscore or hyphen."
        )


if __name__ == "__main__":
    app()
