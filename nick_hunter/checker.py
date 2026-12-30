import json
from pathlib import Path

PATH = Path(__file__).parent / "sites.json"

def read_sites(sites_path: Path) -> list[dict]:
    """Read the site list from a JSON file."""
    with sites_path.open("r", encoding="utf-8") as file:
        return json.load(file)

if __name__ == "__main__":
    print("Number of sites:", len(read_sites(PATH)))
