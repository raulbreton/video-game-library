from __future__ import annotations
from pathlib import Path

from collections.abc import Callable
from typing import TextIO
import sys

from video_game_library import messages, validators
from video_game_library.models import VideoGame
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

    def _emit_menu(self) -> None:
        for line in MENU_LINES:
            self.output_fn(line)

    def _prompt(self, label: str) -> str:
        return self.input_fn(f"{label}: ")

    def _commit_mutation(
        self,
        apply_fn: Callable[[], None],
        rollback_fn: Callable[[], None],
        success_message: str,
    ) -> None:
        apply_fn()
        if not self.storage.save(self.games):
            rollback_fn()
            self.output_fn(messages.ERR_UNABLE_TO_SAVE)
            return
        self.output_fn(success_message)

    def _handle_placeholder(self, option: str) -> None:
        # Stubs for upcoming FR-01..FR-12 implementations (T-06..T-11)
        _ = option

    def run(self) -> int:
        load_result = self.storage.load()
        if load_result.status == "read_error":
            self.output_fn(messages.ERR_UNABLE_TO_LOAD)
            return 1
        if load_result.status == "invalid_data":
            self.output_fn(messages.ERR_SAVED_DATA_INVALID)
            return 1
        if load_result.status == "missing":
            self.games = []
            self.output_fn(messages.MSG_NO_SAVED_LIBRARY)
        else:
            self.games = load_result.games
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
            self._handle_placeholder(choice)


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
