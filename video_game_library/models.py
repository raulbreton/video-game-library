from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class GameStatus(str, Enum):
    NOT_STARTED = "Not started"
    PLAYING = "Playing"
    COMPLETED = "Completed"
    ABANDONED = "Abandoned"

    @classmethod
    def from_input(cls, value: str) -> GameStatus | None:
        normalized = value.strip().casefold()
        for status in cls:
            if status.value.casefold() == normalized:
                return status
        return None


@dataclass
class VideoGame:
    title: str
    tags: list[str] = field(default_factory=list)
    status: GameStatus = GameStatus.NOT_STARTED
    rating: int | None = None
    playing_time: int = 0
    favourite: bool = False

    def format_line(self) -> str:
        rating_str = "Unrated" if self.rating is None else str(self.rating)
        favourite_str = "Yes" if self.favourite else "No"
        tags_str = "None" if not self.tags else ", ".join(self.tags)
        return (
            f"{self.title} | Status: {self.status.value} | Rating: {rating_str} | "
            f"Playing time: {self.playing_time} min | Favourite: {favourite_str} | "
            f"Tags: {tags_str}"
        )
