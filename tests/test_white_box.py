from __future__ import annotations

import io
import json
from pathlib import Path
import pytest

from video_game_library import main as main_mod, messages, validators
from video_game_library.cli import LibraryCLI
from video_game_library.library_service import LibraryService
from video_game_library.models import GameStatus, VideoGame
from video_game_library.storage import StorageManager


def test_wb_iter1_main_entrypoint_and_unrated_format(tmp_path: Path) -> None:
    db = tmp_path / "library.json"
    game = VideoGame(title="Limbo")
    assert "Rating: Unrated" in game.format_line()
    assert "Favourite: No" in game.format_line()
    assert "Tags: None" in game.format_line()

    stdin_buf = io.StringIO("0\n")
    stdout_buf = io.StringIO()
    exit_code = main_mod.cli_main([str(db)], stdin=stdin_buf, stdout=stdout_buf)
    assert exit_code == 0
    assert messages.MSG_GOODBYE in stdout_buf.getvalue()

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr("sys.argv", ["prog", str(db)])
        mp.setattr("sys.stdin", io.StringIO("0\n"))
        mp.setattr("sys.stdout", io.StringIO())
        assert main_mod.run_app() == 0


def test_wb_iter1_storage_validation_branches_and_write_error(
    tmp_path: Path,
) -> None:
    sm = StorageManager(tmp_path / "lib.json")

    # Root not dict or wrong keys
    sm.file_path.write_text("[]", encoding="utf-8")
    assert sm.load().status == "invalid_data"
    sm.file_path.write_text('{"games": [], "extra": 1}', encoding="utf-8")
    assert sm.load().status == "invalid_data"
    sm.file_path.write_text('{"games": {}}', encoding="utf-8")
    assert sm.load().status == "invalid_data"

    def check_invalid_game(game_obj: object) -> None:
        sm.file_path.write_text(
            json.dumps({"games": [game_obj]}), encoding="utf-8"
        )
        assert sm.load().status == "invalid_data"

    check_invalid_game("not-a-dict")
    check_invalid_game({"title": "A"})
    check_invalid_game(
        {
            "title": 123,
            "tags": [],
            "status": "Not started",
            "rating": None,
            "playing_time": 0,
            "favourite": False,
        }
    )
    check_invalid_game(
        {
            "title": "  ",
            "tags": [],
            "status": "Not started",
            "rating": None,
            "playing_time": 0,
            "favourite": False,
        }
    )
    check_invalid_game(
        {
            "title": "A" * 101,
            "tags": [],
            "status": "Not started",
            "rating": None,
            "playing_time": 0,
            "favourite": False,
        }
    )
    check_invalid_game(
        {
            "title": "A",
            "tags": "not-a-list",
            "status": "Not started",
            "rating": None,
            "playing_time": 0,
            "favourite": False,
        }
    )
    check_invalid_game(
        {
            "title": "A",
            "tags": [123],
            "status": "Not started",
            "rating": None,
            "playing_time": 0,
            "favourite": False,
        }
    )
    check_invalid_game(
        {
            "title": "A",
            "tags": ["x" * 31],
            "status": "Not started",
            "rating": None,
            "playing_time": 0,
            "favourite": False,
        }
    )
    check_invalid_game(
        {
            "title": "A",
            "tags": ["RPG", "rpg"],
            "status": "Not started",
            "rating": None,
            "playing_time": 0,
            "favourite": False,
        }
    )
    check_invalid_game(
        {
            "title": "A",
            "tags": [],
            "status": 99,
            "rating": None,
            "playing_time": 0,
            "favourite": False,
        }
    )
    check_invalid_game(
        {
            "title": "A",
            "tags": [],
            "status": "playing",
            "rating": None,
            "playing_time": 10,
            "favourite": False,
        }
    )
    check_invalid_game(
        {
            "title": "A",
            "tags": [],
            "status": "Playing",
            "rating": "9",
            "playing_time": 10,
            "favourite": False,
        }
    )
    check_invalid_game(
        {
            "title": "A",
            "tags": [],
            "status": "Playing",
            "rating": 11,
            "playing_time": 10,
            "favourite": False,
        }
    )
    check_invalid_game(
        {
            "title": "A",
            "tags": [],
            "status": "Playing",
            "rating": None,
            "playing_time": "10",
            "favourite": False,
        }
    )
    check_invalid_game(
        {
            "title": "A",
            "tags": [],
            "status": "Playing",
            "rating": None,
            "playing_time": 200_000,
            "favourite": False,
        }
    )
    check_invalid_game(
        {
            "title": "A",
            "tags": [],
            "status": "Playing",
            "rating": None,
            "playing_time": 10,
            "favourite": "yes",
        }
    )
    check_invalid_game(
        {
            "title": "A",
            "tags": [],
            "status": "Not started",
            "rating": 5,
            "playing_time": 0,
            "favourite": False,
        }
    )
    check_invalid_game(
        {
            "title": "A",
            "tags": [],
            "status": "Playing",
            "rating": None,
            "playing_time": 0,
            "favourite": False,
        }
    )

    # Duplicate titles case-insensitively in JSON
    sm.file_path.write_text(
        json.dumps(
            {
                "games": [
                    {
                        "title": "Portal",
                        "tags": [],
                        "status": "Not started",
                        "rating": None,
                        "playing_time": 0,
                        "favourite": False,
                    },
                    {
                        "title": "portal",
                        "tags": [],
                        "status": "Not started",
                        "rating": None,
                        "playing_time": 0,
                        "favourite": False,
                    },
                ]
            }
        ),
        encoding="utf-8",
    )
    assert sm.load().status == "invalid_data"

    # Simulate OSError during save
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr("os.replace", lambda _src, _dst: (_ for _ in ()).throw(OSError("disk full")))
        assert sm.save([VideoGame(title="Portal")]) is False


def test_wb_iter1_service_search_sort_and_validators() -> None:
    assert validators.parse_strict_int("-5") == -5
    assert validators.validate_rating_input("abc")[1] == messages.ERR_RATING_NOT_INT
    assert validators.validate_rating_input("12")[1] == messages.ERR_RATING_RANGE
    assert validators.validate_favourite_option("3")[1] == messages.ERR_INVALID_FAVOURITE_OPTION

    g1 = VideoGame(
        title="Braid",
        tags=["Indie"],
        status=GameStatus.PLAYING,
        rating=None,
        playing_time=50,
        favourite=False,
    )
    g2 = VideoGame(
        title="Abzu",
        tags=["Exploration"],
        status=GameStatus.ABANDONED,
        rating=7,
        playing_time=120,
        favourite=True,
    )
    svc = LibraryService([g1, g2])

    # Search filter errors and no-match branch
    assert svc.search_games("", "", "BadStatus", "", "").message == messages.ERR_INVALID_STATUS
    assert svc.search_games("", "", "", "0", "").message == messages.ERR_MIN_RATING_RANGE
    assert svc.search_games("", "", "", "11", "").message == messages.ERR_MIN_RATING_RANGE
    assert svc.search_games("", "", "", "", "maybe").message == messages.ERR_INVALID_FAVOURITE_FILTER
    assert svc.search_games("zzz", "", "", "", "").message == messages.MSG_NO_MATCHING_GAMES
    assert svc.search_games("", "zzz", "", "", "").message == messages.MSG_NO_MATCHING_GAMES
    assert svc.search_games("", "", "Completed", "", "").message == messages.MSG_NO_MATCHING_GAMES
    assert svc.search_games("", "", "", "9", "").message == messages.MSG_NO_MATCHING_GAMES
    assert svc.search_games("", "", "", "", "Y").lines == [g2.format_line()]

    # Sort options 1 and 3 (option 2 already tested in black-box)
    s1 = svc.list_and_sort_games("1")
    assert s1.lines is not None and s1.lines[0].startswith("Abzu |")
    s3 = svc.list_and_sort_games("3")
    assert s3.lines is not None and s3.lines[0].startswith("Abzu |")


def test_wb_iter1_cli_early_exits_and_eof(tmp_path: Path) -> None:
    db = tmp_path / "cli_wb.json"
    inputs = iter(
        [
            "2", "Ghost",
            "3", "Ghost",
            "4", "Ghost",
            "5", "Ghost",
            "6", "Ghost",
            "7", "Ghost",
            "8", "Ghost",
            "9", "Ghost",
            "11", "1",
            "12",
            "10", "Ghost", "", "", "", "",
        ]
    )
    outputs: list[str] = []
    cli = LibraryCLI(
        storage=StorageManager(db),
        input_fn=lambda _p: next(inputs),
        output_fn=outputs.append,
    )
    with pytest.raises(StopIteration):
        cli.run()
    assert outputs.count(messages.ERR_GAME_NOT_FOUND) == 8
