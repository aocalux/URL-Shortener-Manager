import os
import random
import tempfile
from pathlib import Path
from threading import RLock
from urllib.parse import urlsplit

import ALLOWED_CHARS
import LINK_BLACKLIST
from MAGIC_NUMBERS import (
    INVALID_LINK, LINK_NOT_FOUND, RANDOM_LINK, RANDOM_LINK_LEN,
    RANDOM_LINK_LEN_VARIATION, SHORTCODE_IN_USE,
)

BLACKLIST = set(LINK_BLACKLIST.getBlacklist())
ALLOWED = ALLOWED_CHARS.get()
lock = RLock()


def checkBlacklist(code):
    if (not code.strip() or code.upper() in BLACKLIST
            or any(c not in ALLOWED for c in code.upper())):
        return INVALID_LINK


def valid_destination(url):
    if any(c.isspace() or c in '<>"\\' or ord(c) < 32 or ord(c) == 127 for c in url):
        return False
    try:
        parts = urlsplit(url)
        _ = parts.port  # Raises ValueError for malformed or out-of-range ports.
        return parts.scheme in ("http", "https") and bool(parts.hostname)
    except ValueError:
        return False


def is_link(directory):
    index = directory / "index.html"
    if (checkBlacklist(directory.name) == INVALID_LINK or directory.is_symlink()
            or index.is_symlink() or not index.is_file()):
        return False
    with index.open("r", encoding="utf-8", errors="replace") as file:
        return valid_destination(file.readline().strip())


def getTemplate():
    return Path(__file__).with_name("linktemplate.html").read_text(encoding="utf-8")


def _write(directory, destination):
    content = getTemplate().replace("{link.destination}", destination)
    file = tempfile.NamedTemporaryFile(dir=directory, delete=False)
    temp = Path(file.name)
    try:
        with file:
            file.write(content.encode("utf-8"))
        temp.chmod(0o644)
        temp.replace(directory / "index.html")
    finally:
        temp.unlink(missing_ok=True)


def create(linkDetails, folderPath):
    code, destination = linkDetails
    if not valid_destination(destination):
        return INVALID_LINK
    with lock:
        if code == RANDOM_LINK:
            alphabet = "".join(c for c in ALLOWED if c.isascii() and c.isalnum())
            if not alphabet:
                return INVALID_LINK
            for _ in range(100):
                length = RANDOM_LINK_LEN + random.randint(
                    -RANDOM_LINK_LEN_VARIATION, RANDOM_LINK_LEN_VARIATION
                )
                code = "".join(random.choices(alphabet, k=length)).lower()
                if checkBlacklist(code) is None and not os.path.lexists(Path(folderPath) / code):
                    break
            else:
                return SHORTCODE_IN_USE
            linkDetails[0] = code
        if checkBlacklist(code) == INVALID_LINK:
            return INVALID_LINK
        directory = Path(folderPath) / code
        try:
            directory.mkdir()
        except FileExistsError:
            return SHORTCODE_IN_USE
        try:
            _write(directory, destination)
        except OSError:
            directory.rmdir()
            raise


def editLink(linkDetails, folderPath):
    code, destination = linkDetails
    if checkBlacklist(code) == INVALID_LINK or not valid_destination(destination):
        return INVALID_LINK
    with lock:
        directory = Path(folderPath) / code
        if not is_link(directory):
            return LINK_NOT_FOUND
        _write(directory, destination)


def delLink(linkDetails, folderPath):
    code = linkDetails[0]
    if checkBlacklist(code) == INVALID_LINK:
        return INVALID_LINK
    with lock:
        directory = Path(folderPath) / code
        if not is_link(directory):
            return LINK_NOT_FOUND
        if len(list(directory.iterdir())) != 1:
            return INVALID_LINK
        (directory / "index.html").unlink()
        directory.rmdir()


def editShortcode(oldShortcode, newShortcode, destination, folderPath):
    if any(checkBlacklist(code) == INVALID_LINK for code in (oldShortcode, newShortcode)):
        return INVALID_LINK
    with lock:
        old = Path(folderPath) / oldShortcode
        new = Path(folderPath) / newShortcode
        if not is_link(old):
            return LINK_NOT_FOUND
        if os.path.lexists(new):
            return SHORTCODE_IN_USE
        old.rename(new)
