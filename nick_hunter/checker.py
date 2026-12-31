import json
from pathlib import Path
from urllib import parse

PATH = Path(__file__).parent / "sites.json"

def read_sites(sites_path: Path) -> list[dict]:
    """Read the site list from a JSON file."""
    with sites_path.open("r", encoding="utf-8") as file:
        return json.load(file)

def build_url(site: dict, nick: str) -> str:
    """Build the URL to check for the given site and nick."""
    nick = parse.quote(nick, safe="") # Replace special characters in string 
    if site["check_url"]:
        return site["check_url"].replace("{nick}", nick)
    else:
        return site["profile_url"].replace("{nick}", nick)



if __name__ == "__main__":
    print("Number of sites:", len(read_sites(PATH)))
