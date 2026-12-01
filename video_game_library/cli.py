from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
import sys
from typing import TextIO

from video_game_library import messages, validators
from video_game_library.library_service import LibraryService, ServiceResult
from video_game_library.models import GameStatus, VideoGame
from video_game_library.storage import DEFAULT_STORAGE_PATH, StorageManager

InputFn = Callable[[str], str]
OutputFn = Callable[[str], None]

MENU_LINES = (
    "=== Video Game Library ===",
    "1. Add game",
    "2. Rename game",
    "3. Remove game",
    "4. Add tag",
    "5. Remove tag",
    "6. Update game status",
    "7. Register playing time",
    "8. Rate game",
    "9. Manage favourites",
    "10. Search and filter games",
    "11. List and sort games",
    "12. Display library statistics",
    "0. Exit",
)


class LibraryCLI:
    def __init__(
        self,
        storage: StorageManager | None = None,
        input_fn: InputFn | None = None,
        output_fn: OutputFn | None = None,
    ) -> None:
        self.storage = storage or StorageManager(DEFAULT_STORAGE_PATH)
        self.input_fn: InputFn = input_fn or (lambda prompt: input(prompt))
        self.output_fn: OutputFn = output_fn or print
        self.games: list[VideoGame] = []
        self.service = LibraryService(self.games)

    def _emit_menu(self) -> None:
        for line in MENU_LINES:
            self.output_fn(line)

    def _prompt(self, label: str) -> str:
        return self.input_fn(f"{label}: ")

    def _sync_games(self, games: list[VideoGame]) -> None:
        self.games = games
        self.service.games = self.games

    def _finalize_result(
        self,
        result: ServiceResult,
        rollback_fn: Callable[[], None] | None = None,
    ) -> None:
        if not result.ok:
            if rollback_fn is not None:
                rollback_fn()
            self.output_fn(result.message)
            return

        if result.changed:
            if not self.storage.save(self.games):
                if rollback_fn is not None:
                    rollback_fn()
                self.output_fn(messages.ERR_UNABLE_TO_SAVE)
                return

        if result.lines:
            for line in result.lines:
                self.output_fn(line)
        if result.message:
            self.output_fn(result.message)

    def _handle_add_game(self) -> None:
        raw_title = self._prompt("Enter game title")
        snapshot = list(self.games)

        def rollback() -> None:
            self._sync_games(snapshot)

        result = self.service.add_game(raw_title)
        self._finalize_result(result, rollback_fn=rollback)

    def _handle_rename_game(self) -> None:
        raw_current = self._prompt("Enter current game title")
        game = self.service.find_game_by_title(raw_current)
        if game is None:
            self.output_fn(messages.ERR_GAME_NOT_FOUND)
            return

        old_title = game.title
        raw_new = self._prompt("Enter new game title")

        def rollback() -> None:
            game.title = old_title

        result = self.service.rename_game(raw_current, raw_new)
        self._finalize_result(result, rollback_fn=rollback)

    def _handle_remove_game(self) -> None:
        raw_title = self._prompt("Enter game title")
        game = self.service.find_game_by_title(raw_title)
        if game is None:
            self.output_fn(messages.ERR_GAME_NOT_FOUND)
            return

        game_index = self.games.index(game)
        removed_game = game
        raw_confirm = self._prompt(messages.PROMPT_CONFIRM_REMOVE_GAME)

        def rollback() -> None:
            if removed_game not in self.games:
                self.games.insert(game_index, removed_game)

        result = self.service.confirm_and_remove_game(raw_title, raw_confirm)
        self._finalize_result(result, rollback_fn=rollback)

    def _handle_add_tag(self) -> None:
        raw_title = self._prompt("Enter game title")
        game = self.service.find_game_by_title(raw_title)
        if game is None:
            self.output_fn(messages.ERR_GAME_NOT_FOUND)
            return

        old_tags = list(game.tags)
        raw_tag = self._prompt("Enter tag")

        def rollback() -> None:
            game.tags = old_tags

        result = self.service.add_tag(raw_title, raw_tag)
        self._finalize_result(result, rollback_fn=rollback)

    def _handle_remove_tag(self) -> None:
        raw_title = self._prompt("Enter game title")
        game = self.service.find_game_by_title(raw_title)
        if game is None:
            self.output_fn(messages.ERR_GAME_NOT_FOUND)
            return

        old_tags = list(game.tags)
        raw_tag = self._prompt("Enter tag")

        def rollback() -> None:
            game.tags = old_tags

        result = self.service.remove_tag(raw_title, raw_tag)
        self._finalize_result(result, rollback_fn=rollback)

    def _handle_update_status(self) -> None:
        raw_title = self._prompt("Enter game title")
        game = self.service.find_game_by_title(raw_title)
        if game is None:
            self.output_fn(messages.ERR_GAME_NOT_FOUND)
            return

        raw_status = self._prompt("Enter new status")
        target_status = validators.parse_status(raw_status)
        raw_confirm: str | None = None
        if (
            target_status == GameStatus.NOT_STARTED
            and game.status != GameStatus.NOT_STARTED
        ):
            raw_confirm = self._prompt(messages.PROMPT_CONFIRM_RESET_PROGRESS)

        old_status = game.status
        old_time = game.playing_time
        old_rating = game.rating

        def rollback() -> None:
            game.status = old_status
            game.playing_time = old_time
            game.rating = old_rating

        result = self.service.update_game_status(raw_title, raw_status, raw_confirm)
        self._finalize_result(result, rollback_fn=rollback)

    def _handle_register_playing_time(self) -> None:
        raw_title = self._prompt("Enter game title")
        game = self.service.find_game_by_title(raw_title)
        if game is None:
            self.output_fn(messages.ERR_GAME_NOT_FOUND)
            return

        if game.status in (GameStatus.COMPLETED, GameStatus.ABANDONED):
            self.output_fn(messages.ERR_REGISTER_TIME_REQUIRES_PLAYING)
            return

        raw_minutes = self._prompt("Enter session duration in minutes")
        old_status = game.status
        old_time = game.playing_time

        def rollback() -> None:
            game.status = old_status
            game.playing_time = old_time

        result = self.service.register_playing_time(raw_title, raw_minutes)
        self._finalize_result(result, rollback_fn=rollback)

    def _handle_rate_game(self) -> None:
        raw_title = self._prompt("Enter game title")
        game = self.service.find_game_by_title(raw_title)
        if game is None:
            self.output_fn(messages.ERR_GAME_NOT_FOUND)
            return

        if game.status == GameStatus.NOT_STARTED:
            self.output_fn(messages.ERR_RATE_UNSTARTED_GAME)
            return

        raw_rating = self._prompt("Enter rating (1-10, or 0 to remove)")
        old_rating = game.rating

        def rollback() -> None:
            game.rating = old_rating

        result = self.service.rate_game(raw_title, raw_rating)
        self._finalize_result(result, rollback_fn=rollback)

    def _handle_manage_favourites(self) -> None:
        raw_title = self._prompt("Enter game title")
        game = self.service.find_game_by_title(raw_title)
        if game is None:
            self.output_fn(messages.ERR_GAME_NOT_FOUND)
            return

        raw_option = self._prompt("Enter 1 to mark as favourite or 2 to unmark")
        old_favourite = game.favourite

        def rollback() -> None:
            game.favourite = old_favourite

        result = self.service.manage_favourite(raw_title, raw_option)
        self._finalize_result(result, rollback_fn=rollback)

    def _handle_search_games(self) -> None:
        raw_title = self._prompt("Enter title text")
        raw_tag = self._prompt("Enter tag text")
        raw_status = self._prompt("Enter status")
        raw_min_rating = self._prompt("Enter minimum rating")
        raw_favourite = self._prompt("Enter favourite filter (Y/N)")

        result = self.service.search_games(
            raw_title, raw_tag, raw_status, raw_min_rating, raw_favourite
        )
        self._finalize_result(result)

    def _handle_list_and_sort(self) -> None:
        if not self.games:
            self.output_fn(messages.MSG_LIBRARY_EMPTY)
            return

        raw_sort = self._prompt(
            "Select sorting option (1: Title, 2: Rating, 3: Playing time)"
        )
        result = self.service.list_and_sort_games(raw_sort)
        self._finalize_result(result)

    def _handle_statistics(self) -> None:
        result = self.service.get_statistics()
        self._finalize_result(result)

    def _handle_option(self, option: str) -> None:
        if option == "1":
            self._handle_add_game()
        elif option == "2":
            self._handle_rename_game()
        elif option == "3":
            self._handle_remove_game()
        elif option == "4":
            self._handle_add_tag()
        elif option == "5":
            self._handle_remove_tag()
        elif option == "6":
            self._handle_update_status()
        elif option == "7":
            self._handle_register_playing_time()
        elif option == "8":
            self._handle_rate_game()
        elif option == "9":
            self._handle_manage_favourites()
        elif option == "10":
            self._handle_search_games()
        elif option == "11":
            self._handle_list_and_sort()
        elif option == "12":
            self._handle_statistics()

    def run(self) -> int:
        load_result = self.storage.load()
        if load_result.status == "read_error":
            self.output_fn(messages.ERR_UNABLE_TO_LOAD)
            return 1
        if load_result.status == "invalid_data":
            self.output_fn(messages.ERR_SAVED_DATA_INVALID)
            return 1
        if load_result.status == "missing":
            self._sync_games([])
            self.output_fn(messages.MSG_NO_SAVED_LIBRARY)
        else:
            self._sync_games(load_result.games)
            self.output_fn(messages.MSG_LIBRARY_LOADED)

        while True:
            self._emit_menu()
            raw_choice = self._prompt("Select an option")
            choice = validators.parse_menu_option(raw_choice)
            if choice is None:
                self.output_fn(messages.ERR_INVALID_MENU_OPTION)
                continue
            if choice == "0":
                self.output_fn(messages.MSG_GOODBYE)
                return 0
            self._handle_option(choice)


def main(
    argv: list[str] | None = None,
    stdin: TextIO | None = None,
    stdout: TextIO | None = None,
) -> int:
    args = sys.argv[1:] if argv is None else argv
    storage_path = Path(args[0]) if args else DEFAULT_STORAGE_PATH
    in_stream = sys.stdin if stdin is None else stdin
    out_stream = sys.stdout if stdout is None else stdout

    def read_line(_prompt: str) -> str:
        line = in_stream.readline()
        if line == "":
            raise EOFError
        return line.rstrip("\r\n")

    def write_line(text: str) -> None:
        out_stream.write(f"{text}\n")

    cli = LibraryCLI(
        storage=StorageManager(storage_path),
        input_fn=read_line,
        output_fn=write_line,
    )
    return cli.run()
