from __future__ import annotations

from dataclasses import dataclass

from video_game_library import messages, validators
from video_game_library.models import GameStatus, VideoGame

_ALLOWED_MANUAL_TRANSITIONS: dict[GameStatus, frozenset[GameStatus]] = {
    GameStatus.NOT_STARTED: frozenset(),
    GameStatus.PLAYING: frozenset({GameStatus.COMPLETED, GameStatus.ABANDONED}),
    GameStatus.COMPLETED: frozenset({GameStatus.PLAYING}),
    GameStatus.ABANDONED: frozenset({GameStatus.PLAYING}),
}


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

    def add_tag(self, raw_title: str, raw_tag: str) -> ServiceResult:
        game = self.find_game_by_title(raw_title)
        if game is None:
            return ServiceResult(ok=False, message=messages.ERR_GAME_NOT_FOUND)

        valid, err_msg, tag = validators.validate_tag_for_add(raw_tag)
        if not valid or tag is None:
            return ServiceResult(ok=False, message=err_msg)

        tag_key = tag.casefold()
        for existing in game.tags:
            if existing.casefold() == tag_key:
                return ServiceResult(ok=False, message=messages.ERR_TAG_DUPLICATE)

        game.tags.append(tag)
        return ServiceResult(ok=True, message=messages.MSG_TAG_ADDED, changed=True)

    def remove_tag(self, raw_title: str, raw_tag: str) -> ServiceResult:
        game = self.find_game_by_title(raw_title)
        if game is None:
            return ServiceResult(ok=False, message=messages.ERR_GAME_NOT_FOUND)

        valid, err_msg, tag = validators.validate_tag_for_remove(raw_tag)
        if not valid or tag is None:
            return ServiceResult(ok=False, message=err_msg)

        tag_key = tag.casefold()
        for idx, existing in enumerate(game.tags):
            if existing.casefold() == tag_key:
                game.tags.pop(idx)
                return ServiceResult(
                    ok=True, message=messages.MSG_TAG_REMOVED, changed=True
                )

        return ServiceResult(ok=False, message=messages.ERR_TAG_NOT_ASSIGNED)

    def update_game_status(
        self,
        raw_title: str,
        raw_status: str,
        raw_reset_confirmation: str | None = None,
    ) -> ServiceResult:
        game = self.find_game_by_title(raw_title)
        if game is None:
            return ServiceResult(ok=False, message=messages.ERR_GAME_NOT_FOUND)

        target_status = validators.parse_status(raw_status)
        if target_status is None:
            return ServiceResult(ok=False, message=messages.ERR_INVALID_STATUS)

        if target_status == game.status:
            return ServiceResult(
                ok=True, message=messages.MSG_STATUS_ALREADY_SET, changed=False
            )

        if (
            game.status == GameStatus.NOT_STARTED
            and target_status == GameStatus.PLAYING
        ):
            return ServiceResult(
                ok=False, message=messages.ERR_START_WITH_PLAYING_TIME
            )

        if target_status == GameStatus.NOT_STARTED:
            confirmed = validators.parse_yn(raw_reset_confirmation or "")
            if confirmed is None:
                return ServiceResult(ok=False, message=messages.ERR_INVALID_YN)
            if not confirmed:
                return ServiceResult(
                    ok=True, message=messages.MSG_OPERATION_CANCELLED, changed=False
                )
            game.status = GameStatus.NOT_STARTED
            game.playing_time = 0
            game.rating = None
            return ServiceResult(
                ok=True, message=messages.MSG_PROGRESS_RESET, changed=True
            )

        if target_status not in _ALLOWED_MANUAL_TRANSITIONS[game.status]:
            return ServiceResult(
                ok=False, message=messages.ERR_INVALID_STATUS_TRANSITION
            )

        game.status = target_status
        return ServiceResult(ok=True, message=messages.MSG_STATUS_UPDATED, changed=True)

    def register_playing_time(self, raw_title: str, raw_minutes: str) -> ServiceResult:
        game = self.find_game_by_title(raw_title)
        if game is None:
            return ServiceResult(ok=False, message=messages.ERR_GAME_NOT_FOUND)

        if game.status in (GameStatus.COMPLETED, GameStatus.ABANDONED):
            return ServiceResult(
                ok=False, message=messages.ERR_REGISTER_TIME_REQUIRES_PLAYING
            )

        valid, err_msg, minutes = validators.validate_session_minutes(raw_minutes)
        if not valid or minutes is None:
            return ServiceResult(ok=False, message=err_msg)

        if game.playing_time + minutes > validators.MAX_TOTAL_PLAYING_TIME:
            return ServiceResult(
                ok=False, message=messages.ERR_MAX_PLAYING_TIME_EXCEEDED
            )

        game.playing_time += minutes
        if game.status == GameStatus.NOT_STARTED:
            game.status = GameStatus.PLAYING

        return ServiceResult(
            ok=True, message=messages.MSG_PLAYING_TIME_REGISTERED, changed=True
        )

    def rate_game(self, raw_title: str, raw_rating: str) -> ServiceResult:
        game = self.find_game_by_title(raw_title)
        if game is None:
            return ServiceResult(ok=False, message=messages.ERR_GAME_NOT_FOUND)

        if game.status == GameStatus.NOT_STARTED:
            return ServiceResult(ok=False, message=messages.ERR_RATE_UNSTARTED_GAME)

        valid, err_msg, rating_val = validators.validate_rating_input(raw_rating)
        if not valid or rating_val is None:
            return ServiceResult(ok=False, message=err_msg)

        if rating_val == 0:
            if game.rating is None:
                return ServiceResult(
                    ok=True, message=messages.MSG_NO_RATING_TO_REMOVE, changed=False
                )
            game.rating = None
            return ServiceResult(
                ok=True, message=messages.MSG_RATING_REMOVED, changed=True
            )

        game.rating = rating_val
        return ServiceResult(ok=True, message=messages.MSG_GAME_RATED, changed=True)

    def manage_favourite(self, raw_title: str, raw_option: str) -> ServiceResult:
        game = self.find_game_by_title(raw_title)
        if game is None:
            return ServiceResult(ok=False, message=messages.ERR_GAME_NOT_FOUND)

        valid, err_msg, option = validators.validate_favourite_option(raw_option)
        if not valid or option is None:
            return ServiceResult(ok=False, message=err_msg)

        if option == "1":
            if game.favourite:
                return ServiceResult(
                    ok=True, message=messages.MSG_ALREADY_FAVOURITE, changed=False
                )
            game.favourite = True
            return ServiceResult(
                ok=True, message=messages.MSG_ADDED_TO_FAVOURITES, changed=True
            )

        if not game.favourite:
            return ServiceResult(
                ok=True, message=messages.MSG_NOT_FAVOURITE, changed=False
            )
        game.favourite = False
        return ServiceResult(
            ok=True, message=messages.MSG_REMOVED_FROM_FAVOURITES, changed=True
        )
