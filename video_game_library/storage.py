from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from video_game_library import validators
from video_game_library.models import GameStatus, VideoGame

DEFAULT_STORAGE_PATH = Path(__file__).resolve().parent / "data" / "library.json"

LoadStatus = Literal["loaded", "missing", "read_error", "invalid_data"]

_REQUIRED_GAME_KEYS = frozenset({
    "title",
    "tags",
    "status",
    "rating",
    "playing_time",
    "favourite",
})


@dataclass
class LoadResult:
    status: LoadStatus
    games: list[VideoGame]


def _is_strict_bool(value: object) -> bool:
    return isinstance(value, bool)


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _parse_game_dict(raw_game: object, seen_titles: set[str]) -> VideoGame:
    if not isinstance(raw_game, dict):
        raise ValueError("Game entry must be an object.")
    if set(raw_game.keys()) != _REQUIRED_GAME_KEYS:
        raise ValueError("Invalid game keys.")

    raw_title = raw_game["title"]
    if not isinstance(raw_title, str):
        raise ValueError("Title must be a string.")
    ok_title, _, title = validators.validate_title(raw_title)
    if not ok_title or title is None or title != raw_title:
        raise ValueError("Invalid title.")
    title_key = title.casefold()
    if title_key in seen_titles:
        raise ValueError("Duplicate game title.")

    raw_tags = raw_game["tags"]
    if not isinstance(raw_tags, list):
        raise ValueError("Tags must be a list.")
    tags: list[str] = []
    seen_tags: set[str] = set()
    for raw_tag in raw_tags:
        if not isinstance(raw_tag, str):
            raise ValueError("Tag must be a string.")
        ok_tag, _, tag = validators.validate_tag_for_add(raw_tag)
        if not ok_tag or tag is None or tag != raw_tag:
            raise ValueError("Invalid tag.")
        tag_key = tag.casefold()
        if tag_key in seen_tags:
            raise ValueError("Duplicate tag within game.")
        seen_tags.add(tag_key)
        tags.append(tag)

    raw_status = raw_game["status"]
    if not isinstance(raw_status, str):
        raise ValueError("Status must be a string.")
    status = GameStatus.from_input(raw_status)
    if status is None or status.value != raw_status:
        raise ValueError("Invalid status.")

    raw_rating = raw_game["rating"]
    if raw_rating is None:
        rating: int | None = None
    elif _is_strict_int(raw_rating):
        if raw_rating < validators.MIN_RATING or raw_rating > validators.MAX_RATING:
            raise ValueError("Rating out of range.")
        rating = raw_rating
    else:
        raise ValueError("Invalid rating type.")

    raw_playing_time = raw_game["playing_time"]
    if not _is_strict_int(raw_playing_time):
        raise ValueError("Invalid playing time type.")
    if (
        raw_playing_time < 0
        or raw_playing_time > validators.MAX_TOTAL_PLAYING_TIME
    ):
        raise ValueError("Playing time out of range.")

    raw_favourite = raw_game["favourite"]
    if not _is_strict_bool(raw_favourite):
        raise ValueError("Favourite must be boolean.")

    if status == GameStatus.NOT_STARTED:
        if rating is not None or raw_playing_time != 0:
            raise ValueError("Not started game must have no rating and 0 time.")
    else:
        if raw_playing_time <= 0:
            raise ValueError("Started game must have positive playing time.")

    seen_titles.add(title_key)
    return VideoGame(
        title=title,
        tags=tags,
        status=status,
        rating=rating,
        playing_time=raw_playing_time,
        favourite=raw_favourite,
    )


def _serialize_games(games: list[VideoGame]) -> str:
    payload = {
        "games": [
            {
                "title": game.title,
                "tags": list(game.tags),
                "status": game.status.value,
                "rating": game.rating,
                "playing_time": game.playing_time,
                "favourite": game.favourite,
            }
            for game in games
        ]
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)


class StorageManager:
    def __init__(self, file_path: Path | str = DEFAULT_STORAGE_PATH) -> None:
        self.file_path = Path(file_path)

    def load(self) -> LoadResult:
        try:
            exists = self.file_path.exists()
        except OSError:
            return LoadResult(status="read_error", games=[])

        if not exists:
            return LoadResult(status="missing", games=[])

        try:
            content = self.file_path.read_text(encoding="utf-8")
        except OSError:
            return LoadResult(status="read_error", games=[])

        try:
            data = json.loads(content)
            if not isinstance(data, dict) or set(data.keys()) != {"games"}:
                raise ValueError("Root must contain only 'games'.")
            raw_games = data["games"]
            if not isinstance(raw_games, list):
                raise ValueError("'games' must be a list.")

            seen_titles: set[str] = set()
            games = [_parse_game_dict(item, seen_titles) for item in raw_games]
        except (ValueError, TypeError, json.JSONDecodeError):
            return LoadResult(status="invalid_data", games=[])

        return LoadResult(status="loaded", games=games)

    def save(self, games: list[VideoGame]) -> bool:
        temp_path: Path | None = None
        try:
            parent_dir = self.file_path.parent
            parent_dir.mkdir(parents=True, exist_ok=True)
            serialized = _serialize_games(games)

            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=parent_dir,
                prefix=".tmp_library_",
                suffix=".json",
                delete=False,
            ) as tmp_file:
                temp_path = Path(tmp_file.name)
                tmp_file.write(serialized)
                tmp_file.flush()
                os.fsync(tmp_file.fileno())

            os.replace(temp_path, self.file_path)
            return True
        except OSError:
            if temp_path is not None:
                try:
                    temp_path.unlink(missing_ok=True)
                except OSError:
                    pass
            return False
