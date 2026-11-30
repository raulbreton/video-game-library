from __future__ import annotations

import re

from video_game_library import messages
from video_game_library.models import GameStatus

_STRICT_INT_RE = re.compile(r"^-?[0-9]+$")
_MENU_OPTIONS = frozenset({
    "0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12"
})

MAX_TITLE_LENGTH = 100
MAX_TAG_LENGTH = 30
MIN_SESSION_MINUTES = 1
MAX_SESSION_MINUTES = 1440
MAX_TOTAL_PLAYING_TIME = 100_000
MIN_RATING = 1
MAX_RATING = 10


def trim_input(raw: str) -> str:
    return raw.strip()


def parse_menu_option(raw: str) -> str | None:
    cleaned = trim_input(raw)
    if cleaned in _MENU_OPTIONS:
        return cleaned
    return None


def parse_strict_int(raw: str) -> int | None:
    cleaned = trim_input(raw)
    if not _STRICT_INT_RE.fullmatch(cleaned):
        return None
    return int(cleaned)


def parse_yn(raw: str) -> bool | None:
    cleaned = trim_input(raw).casefold()
    if cleaned == "y":
        return True
    if cleaned == "n":
        return False
    return None


def validate_title(raw: str) -> tuple[bool, str, str | None]:
    cleaned = trim_input(raw)
    if not cleaned:
        return False, messages.ERR_TITLE_EMPTY, None
    if len(cleaned) > MAX_TITLE_LENGTH:
        return False, messages.ERR_TITLE_TOO_LONG, None
    return True, "", cleaned


def validate_tag_for_add(raw: str) -> tuple[bool, str, str | None]:
    cleaned = trim_input(raw)
    if not cleaned:
        return False, messages.ERR_TAG_EMPTY, None
    if len(cleaned) > MAX_TAG_LENGTH:
        return False, messages.ERR_TAG_TOO_LONG, None
    return True, "", cleaned


def validate_tag_for_remove(raw: str) -> tuple[bool, str, str | None]:
    cleaned = trim_input(raw)
    if not cleaned:
        return False, messages.ERR_TAG_EMPTY, None
    return True, "", cleaned


def parse_status(raw: str) -> GameStatus | None:
    return GameStatus.from_input(trim_input(raw))


def validate_session_minutes(raw: str) -> tuple[bool, str, int | None]:
    value = parse_strict_int(raw)
    if value is None:
        return False, messages.ERR_PLAYING_TIME_NOT_INT, None
    if value < MIN_SESSION_MINUTES or value > MAX_SESSION_MINUTES:
        return False, messages.ERR_SESSION_DURATION_RANGE, None
    return True, "", value


def validate_rating_input(raw: str) -> tuple[bool, str, int | None]:
    value = parse_strict_int(raw)
    if value is None:
        return False, messages.ERR_RATING_NOT_INT, None
    if value == 0:
        return True, "", 0
    if value < MIN_RATING or value > MAX_RATING:
        return False, messages.ERR_RATING_RANGE, None
    return True, "", value


def validate_favourite_option(raw: str) -> tuple[bool, str, str | None]:
    cleaned = trim_input(raw)
    if cleaned in {"1", "2"}:
        return True, "", cleaned
    return False, messages.ERR_INVALID_FAVOURITE_OPTION, None
