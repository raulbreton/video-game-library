from __future__ import annotations

from dataclasses import dataclass

from video_game_library import messages, validators
from video_game_library.models import VideoGame


@dataclass
class ServiceResult:
    ok: bool
    message: str
    changed: bool = False


class LibraryService:
    def __init__(self, games: list[VideoGame] | None = None) -> None:
        self.games: list[VideoGame] = games if games is not None else []

    def find_game_by_title(self, raw_title: str) -> VideoGame | None:
        key = validators.trim_input(raw_title).casefold()
        for game in self.games:
            if game.title.casefold() == key:
                return game
        return None

    def add_game(self, raw_title: str) -> ServiceResult:
        valid, err_msg, title = validators.validate_title(raw_title)
        if not valid or title is None:
            return ServiceResult(ok=False, message=err_msg)

        if self.find_game_by_title(title) is not None:
            return ServiceResult(ok=False, message=messages.ERR_TITLE_DUPLICATE)

        self.games.append(VideoGame(title=title))
        return ServiceResult(ok=True, message=messages.MSG_GAME_ADDED, changed=True)

    def rename_game(self, raw_current_title: str, raw_new_title: str) -> ServiceResult:
        game = self.find_game_by_title(raw_current_title)
        if game is None:
            return ServiceResult(ok=False, message=messages.ERR_GAME_NOT_FOUND)

        valid, err_msg, new_title = validators.validate_title(raw_new_title)
        if not valid or new_title is None:
            return ServiceResult(ok=False, message=err_msg)

        if new_title == game.title:
            return ServiceResult(
                ok=True, message=messages.MSG_TITLE_UNCHANGED, changed=False
            )

        new_key = new_title.casefold()
        for other in self.games:
            if other is not game and other.title.casefold() == new_key:
                return ServiceResult(ok=False, message=messages.ERR_TITLE_DUPLICATE)

        game.title = new_title
        return ServiceResult(ok=True, message=messages.MSG_GAME_RENAMED, changed=True)

    def confirm_and_remove_game(
        self, raw_title: str, raw_confirmation: str
    ) -> ServiceResult:
        game = self.find_game_by_title(raw_title)
        if game is None:
            return ServiceResult(ok=False, message=messages.ERR_GAME_NOT_FOUND)

        confirmed = validators.parse_yn(raw_confirmation)
        if confirmed is None:
            return ServiceResult(ok=False, message=messages.ERR_INVALID_YN)
        if not confirmed:
            return ServiceResult(
                ok=True, message=messages.MSG_OPERATION_CANCELLED, changed=False
            )

        self.games.remove(game)
        return ServiceResult(ok=True, message=messages.MSG_GAME_REMOVED, changed=True)
