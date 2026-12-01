from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP

from video_game_library import messages, validators
from video_game_library.models import GameStatus, VideoGame

_ALLOWED_MANUAL_TRANSITIONS: dict[GameStatus, frozenset[GameStatus]] = {
    GameStatus.NOT_STARTED: frozenset(),
    GameStatus.PLAYING: frozenset({GameStatus.COMPLETED, GameStatus.ABANDONED}),
    GameStatus.COMPLETED: frozenset({GameStatus.PLAYING}),
    GameStatus.ABANDONED: frozenset({GameStatus.PLAYING}),
}

_TWO_DECIMALS = Decimal("0.01")
_ONE_HUNDRED = Decimal("100")


def _format_half_up_2(numerator: int | Decimal, denominator: int | Decimal) -> str:
    value = (Decimal(numerator) / Decimal(denominator)) * _ONE_HUNDRED
    return str(value.quantize(_TWO_DECIMALS, rounding=ROUND_HALF_UP))


def _format_avg_2(total: int, count: int) -> str:
    value = Decimal(total) / Decimal(count)
    return str(value.quantize(_TWO_DECIMALS, rounding=ROUND_HALF_UP))


@dataclass
class ServiceResult:
    ok: bool
    message: str
    changed: bool = False
    lines: list[str] | None = None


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

    def search_games(
        self,
        raw_title: str,
        raw_tag: str,
        raw_status: str,
        raw_min_rating: str,
        raw_favourite: str,
    ) -> ServiceResult:
        title_q = validators.trim_input(raw_title)
        tag_q = validators.trim_input(raw_tag)
        status_q = validators.trim_input(raw_status)
        rating_q = validators.trim_input(raw_min_rating)
        fav_q = validators.trim_input(raw_favourite)

        if not any((title_q, tag_q, status_q, rating_q, fav_q)):
            return ServiceResult(ok=False, message=messages.ERR_NO_SEARCH_CRITERIA)

        status_filter: GameStatus | None = None
        if status_q:
            status_filter = validators.parse_status(status_q)
            if status_filter is None:
                return ServiceResult(ok=False, message=messages.ERR_INVALID_STATUS)

        min_rating_filter: int | None = None
        if rating_q:
            parsed_rating = validators.parse_strict_int(rating_q)
            if (
                parsed_rating is None
                or parsed_rating < validators.MIN_RATING
                or parsed_rating > validators.MAX_RATING
            ):
                return ServiceResult(ok=False, message=messages.ERR_MIN_RATING_RANGE)
            min_rating_filter = parsed_rating

        fav_filter: bool | None = None
        if fav_q:
            parsed_yn = validators.parse_yn(fav_q)
            if parsed_yn is None:
                return ServiceResult(
                    ok=False, message=messages.ERR_INVALID_FAVOURITE_FILTER
                )
            fav_filter = parsed_yn

        title_needle = title_q.casefold()
        tag_needle = tag_q.casefold()

        matches: list[VideoGame] = []
        for game in self.games:
            if title_needle and title_needle not in game.title.casefold():
                continue
            if tag_needle and not any(
                tag_needle in t.casefold() for t in game.tags
            ):
                continue
            if status_filter is not None and game.status != status_filter:
                continue
            if min_rating_filter is not None:
                if game.rating is None or game.rating < min_rating_filter:
                    continue
            if fav_filter is not None and game.favourite != fav_filter:
                continue
            matches.append(game)

        if not matches:
            return ServiceResult(ok=True, message=messages.MSG_NO_MATCHING_GAMES, lines=[])

        matches.sort(key=lambda g: (g.title.casefold(), g.title))
        return ServiceResult(
            ok=True,
            message="",
            lines=[g.format_line() for g in matches],
        )

    def list_and_sort_games(self, raw_sort_option: str) -> ServiceResult:
        if not self.games:
            return ServiceResult(ok=True, message=messages.MSG_LIBRARY_EMPTY, lines=[])

        opt = validators.trim_input(raw_sort_option)
        if opt not in {"1", "2", "3"}:
            return ServiceResult(ok=False, message=messages.ERR_INVALID_SORT_OPTION)

        if opt == "1":
            ordered = sorted(self.games, key=lambda g: (g.title.casefold(), g.title))
        elif opt == "2":
            ordered = sorted(
                self.games,
                key=lambda g: (
                    g.rating is None,
                    -(g.rating or 0),
                    g.title.casefold(),
                    g.title,
                ),
            )
        else:
            ordered = sorted(
                self.games,
                key=lambda g: (-g.playing_time, g.title.casefold(), g.title),
            )

        return ServiceResult(
            ok=True,
            message="",
            lines=[g.format_line() for g in ordered],
        )

    def get_statistics(self) -> ServiceResult:
        total = len(self.games)
        if total == 0:
            return ServiceResult(ok=True, message=messages.MSG_LIBRARY_EMPTY_STATS)

        not_started = sum(1 for g in self.games if g.status == GameStatus.NOT_STARTED)
        playing = sum(1 for g in self.games if g.status == GameStatus.PLAYING)
        completed = sum(1 for g in self.games if g.status == GameStatus.COMPLETED)
        abandoned = sum(1 for g in self.games if g.status == GameStatus.ABANDONED)

        completion_pct = _format_half_up_2(completed, total)
        total_time = sum(g.playing_time for g in self.games)

        rated_values = [g.rating for g in self.games if g.rating is not None]
        if rated_values:
            avg_rating_line = (
                f"Average rating: {_format_avg_2(sum(rated_values), len(rated_values))}"
            )
        else:
            avg_rating_line = messages.MSG_AVERAGE_RATING_NA

        favourites_count = sum(1 for g in self.games if g.favourite)

        max_time = max(g.playing_time for g in self.games)
        if max_time <= 0:
            most_played_line = messages.MSG_MOST_PLAYED_NA
        else:
            top_games = sorted(
                (g.title for g in self.games if g.playing_time == max_time),
                key=lambda t: (t.casefold(), t),
            )
            most_played_line = f"Most played game: {', '.join(top_games)}"

        lines = [
            f"Total games: {total}",
            f"Not started: {not_started}",
            f"Playing: {playing}",
            f"Completed: {completed}",
            f"Abandoned: {abandoned}",
            f"Completion percentage: {completion_pct}%",
            f"Total playing time: {total_time} minutes",
            avg_rating_line,
            f"Favourites: {favourites_count}",
            most_played_line,
        ]
        return ServiceResult(ok=True, message="", lines=lines)
