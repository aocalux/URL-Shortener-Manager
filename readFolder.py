from pathlib import Path

import link
from MAGIC_NUMBERS import INVALID_LINK


def getLinks(folderPath):
    with link.lock:
        return sorted(d.name for d in Path(folderPath).iterdir() if link.is_link(d))


def getDestination(code, folderPath):
    with link.lock:
        directory = Path(folderPath) / code
        if link.checkBlacklist(code) == INVALID_LINK or not link.is_link(directory):
            return INVALID_LINK
        with (directory / "index.html").open(encoding="utf-8") as file:
            return file.readline().strip()
