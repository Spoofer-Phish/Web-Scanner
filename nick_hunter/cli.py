import re

import typer

app = typer.Typer()

PATTERN = r"[a-zA-Z0-9._-]{1,50}"


@app.command()
def get_nick(nick: str) -> None:
    """Check that the nick is valid and print it."""
    if re.fullmatch(PATTERN, nick):
        print(nick)
    else:
        raise typer.BadParameter(
            "Use 1-50 characters: letters a-z, digits, dot, underscore or hyphen."
        )


if __name__ == "__main__":
    app()
