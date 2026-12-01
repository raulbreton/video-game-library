from __future__ import annotations

import io
import json
from pathlib import Path
import runpy
import pytest

from video_game_library import main as main_mod, messages, validators
from video_game_library.cli import LibraryCLI, main as cli_main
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

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(
            "os.replace",
            lambda _src, _dst: (_ for _ in ()).throw(OSError("disk full")),
        )
        assert sm.save([VideoGame(title="Portal")]) is False


def test_wb_iter1_service_search_sort_and_validators() -> None:
    assert validators.parse_strict_int("-5") == -5
    assert (
        validators.validate_rating_input("abc")[1] == messages.ERR_RATING_NOT_INT
    )
    assert (
        validators.validate_rating_input("12")[1] == messages.ERR_RATING_RANGE
    )
    assert (
        validators.validate_favourite_option("3")[1]
        == messages.ERR_INVALID_FAVOURITE_OPTION
    )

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

    assert (
        svc.search_games("", "", "BadStatus", "", "").message
        == messages.ERR_INVALID_STATUS
    )
    assert (
        svc.search_games("", "", "", "0", "").message
        == messages.ERR_MIN_RATING_RANGE
    )
    assert (
        svc.search_games("", "", "", "11", "").message
        == messages.ERR_MIN_RATING_RANGE
    )
    assert (
        svc.search_games("", "", "", "", "maybe").message
        == messages.ERR_INVALID_FAVOURITE_FILTER
    )
    assert (
        svc.search_games("zzz", "", "", "", "").message
        == messages.MSG_NO_MATCHING_GAMES
    )
    assert (
        svc.search_games("", "zzz", "", "", "").message
        == messages.MSG_NO_MATCHING_GAMES
    )
    assert (
        svc.search_games("", "", "Completed", "", "").message
        == messages.MSG_NO_MATCHING_GAMES
    )
    assert (
        svc.search_games("", "", "", "9", "").message
        == messages.MSG_NO_MATCHING_GAMES
    )
    assert svc.search_games("", "", "", "", "Y").lines == [g2.format_line()]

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


def test_wb_iter2_remaining_branches_and_dunder_main(tmp_path: Path) -> None:
    db = tmp_path / "iter2.json"
    sm = StorageManager(db)

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr("sys.argv", ["video_game_library.main", str(db)])
        mp.setattr("sys.stdin", io.StringIO("0\n"))
        mp.setattr("sys.stdout", io.StringIO())
        with pytest.raises(SystemExit) as exc:
            runpy.run_module("video_game_library.main", run_name="__main__")
        assert exc.value.code == 0

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr("sys.argv", ["cli"])
        mp.setattr(
            "video_game_library.cli.DEFAULT_STORAGE_PATH",
            tmp_path / "default_cli.json",
        )
        out_eof = io.StringIO()
        with pytest.raises(EOFError):
            cli_main(stdin=io.StringIO("1\n"), stdout=out_eof)
        assert messages.MSG_NO_SAVED_LIBRARY in out_eof.getvalue()

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(
            Path,
            "exists",
            lambda _self: (_ for _ in ()).throw(OSError("stat failed")),
        )
        assert sm.load().status == "read_error"

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(
            "os.fsync",
            lambda _fd: (_ for _ in ()).throw(OSError("fsync failed")),
        )
        mp.setattr(
            Path,
            "unlink",
            lambda _self, missing_ok=False: (_ for _ in ()).throw(
                OSError("unlink failed")
            ),
        )
        assert sm.save([VideoGame(title="TestGame")]) is False

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(
            Path,
            "mkdir",
            lambda _self, parents=False, exist_ok=False: (_ for _ in ()).throw(
                OSError("mkdir failed")
            ),
        )
        assert sm.save([VideoGame(title="TestGame")]) is False

    svc = LibraryService()
    assert svc.add_game("").ok is False
    assert svc.add_game("GameA").ok is True
    assert svc.add_game("gamea").ok is False
    assert svc.rename_game("Missing", "New").ok is False
    assert svc.rename_game("GameA", "").ok is False
    assert svc.rename_game("GameA", "GameA").message == messages.MSG_TITLE_UNCHANGED
    assert svc.add_game("GameB").ok is True
    assert svc.rename_game("GameB", "gamea").message == messages.ERR_TITLE_DUPLICATE
    assert svc.confirm_and_remove_game("Missing", "y").ok is False
    assert svc.confirm_and_remove_game("GameB", "x").message == messages.ERR_INVALID_YN
    assert svc.confirm_and_remove_game("GameB", "n").message == messages.MSG_OPERATION_CANCELLED
    assert svc.confirm_and_remove_game("GameB", "y").message == messages.MSG_GAME_REMOVED

    assert svc.add_tag("Missing", "t").ok is False
    assert svc.add_tag("GameA", "").ok is False
    assert svc.add_tag("GameA", "x" * 31).ok is False
    assert svc.add_tag("GameA", "RPG").ok is True
    assert svc.add_tag("GameA", "rpg").ok is False
    assert svc.remove_tag("Missing", "RPG").ok is False
    assert svc.remove_tag("GameA", "").ok is False
    assert svc.remove_tag("GameA", "None").ok is False
    assert svc.remove_tag("GameA", "rpg").ok is True

    assert svc.update_game_status("Missing", "Playing").ok is False
    assert svc.update_game_status("GameA", "Bad").ok is False
    assert svc.update_game_status("GameA", "Not started").ok is True
    assert svc.update_game_status("GameA", "Playing").ok is False
    assert svc.update_game_status("GameA", "Completed").ok is False

    assert svc.register_playing_time("Missing", "10").ok is False
    assert svc.register_playing_time("GameA", "bad").ok is False
    assert svc.register_playing_time("GameA", "1500").ok is False
    assert svc.register_playing_time("GameA", "90").ok is True
    assert svc.update_game_status("GameA", "Completed").ok is True
    assert svc.register_playing_time("GameA", "10").ok is False
    assert svc.update_game_status("GameA", "Playing").ok is True
    assert svc.register_playing_time("GameA", "100000").ok is False

    assert svc.rate_game("Missing", "8").ok is False
    g_unstarted = VideoGame(title="Unstarted")
    svc.games.append(g_unstarted)
    assert svc.rate_game("Unstarted", "8").ok is False
    assert svc.rate_game("GameA", "bad").ok is False
    assert svc.rate_game("GameA", "20").ok is False
    assert svc.rate_game("GameA", "0").message == messages.MSG_NO_RATING_TO_REMOVE
    assert svc.rate_game("GameA", "8").ok is True
    assert svc.rate_game("GameA", "0").message == messages.MSG_RATING_REMOVED

    assert svc.manage_favourite("Missing", "1").ok is False
    assert svc.manage_favourite("GameA", "bad").ok is False
    assert svc.manage_favourite("GameA", "1").ok is True
    assert svc.manage_favourite("GameA", "1").ok is True
    assert svc.manage_favourite("GameA", "2").ok is True
    assert svc.manage_favourite("GameA", "2").ok is True

    assert svc.update_game_status("GameA", "Not started", "bad").ok is False
    assert svc.update_game_status("GameA", "Not started", "n").ok is True
    assert svc.update_game_status("GameA", "Not started", "y").ok is True

    svc_stats = LibraryService(
        [
            VideoGame(
                title="SoloTop",
                status=GameStatus.PLAYING,
                playing_time=500,
                rating=None,
            )
        ]
    )
    stats_res = svc_stats.get_statistics()
    assert stats_res.lines is not None
    assert "Most played game: SoloTop" in stats_res.lines
    assert "Average rating: N/A" in stats_res.lines

    cli = LibraryCLI(
        storage=sm,
        input_fn=lambda _p: "0",
        output_fn=lambda _l: None,
    )
    cli._finalize_result(
        LibraryService([VideoGame(title="X")]).search_games("X", "", "", "", ""),
        rollback_fn=None,
    )
    g_keep = VideoGame(title="KeepPresent")
    cli._sync_games([g_keep])
    cli._finalize_result(
        LibraryService([]).add_game("Invalid"),
        rollback_fn=lambda: None,
    )


def test_wb_iter3_final_branches(tmp_path: Path) -> None:
    # 1. library_service.py line 341: sort by rating ("2") with multiple ratings, ties & unrated
    svc_sort = LibraryService(
        [
            VideoGame(title="LowGame", status=GameStatus.PLAYING, rating=4, playing_time=10),
            VideoGame(title="HighGame", status=GameStatus.COMPLETED, rating=10, playing_time=50),
            VideoGame(title="Zed", status=GameStatus.PLAYING, rating=8, playing_time=10),
            VideoGame(title="Ana", status=GameStatus.PLAYING, rating=8, playing_time=20),
            VideoGame(title="UnratedGame", status=GameStatus.NOT_STARTED, rating=None, playing_time=0),
        ]
    )
    sorted_res = svc_sort.list_and_sort_games("2")
    assert sorted_res.ok is True
    assert sorted_res.lines is not None
    assert [line.split(" | ")[0] for line in sorted_res.lines] == [
        "HighGame",
        "Ana",
        "Zed",
        "LowGame",
        "UnratedGame",
    ]

    # 2. cli.py 71->73: _finalize_result with rollback_fn=None when changed=False and when ok=False
    cli_plain = LibraryCLI(
        storage=StorageManager(tmp_path / "plain.json"),
        input_fn=lambda _p: "0",
        output_fn=lambda _l: None,
    )
    unchanged_res = LibraryService([VideoGame(title="Same")]).rename_game("Same", "Same")
    cli_plain._finalize_result(unchanged_res, rollback_fn=None)
    failed_res = LibraryService([]).add_game("")
    cli_plain._finalize_result(failed_res, rollback_fn=None)

    # 3. cli.py line 121: rollback after remove when removed_game is already in self.games
    saved_db = tmp_path / "rem_present.json"
    base_storage = StorageManager(saved_db)
    target_game = VideoGame(title="Target")
    assert base_storage.save([target_game]) is True

    class FailSaveAfterLoad(StorageManager):
        def save(self, games: list[VideoGame]) -> bool:
            return False

    seq_in = iter(["Target", "y"])
    out_log: list[str] = []
    cli_rem = LibraryCLI(
        storage=FailSaveAfterLoad(saved_db),
        input_fn=lambda _p: next(seq_in),
        output_fn=out_log.append,
    )
    loaded = cli_rem.storage.load()
    assert loaded.status == "loaded"
    cli_rem._sync_games(loaded.games)
    present_game = cli_rem.games[0]

    orig_save = cli_rem.storage.save

    def fail_save_after_remove(_games: list[VideoGame]) -> bool:
        return False

    cli_rem.storage.save = fail_save_after_remove  # type: ignore[method-assign]
    cli_rem._handle_remove_game()
    assert messages.ERR_UNABLE_TO_SAVE in out_log
    assert present_game in cli_rem.games

    # 4. cli.py 294->exit: run() loop exit on EOFError after handling a menu option
    eof_inputs = iter(["12"])

    def prompt_then_eof(_prompt: str) -> str:
        try:
            return next(eof_inputs)
        except StopIteration as exc:
            raise EOFError from exc

    eof_outputs: list[str] = []
    cli_eof_loop = LibraryCLI(
        storage=StorageManager(tmp_path / "eof_loop.json"),
        input_fn=prompt_then_eof,
        output_fn=eof_outputs.append,
    )
    with pytest.raises(EOFError):
        cli_eof_loop.run()
    assert messages.MSG_LIBRARY_EMPTY_STATS in eof_outputs


def test_wb_iter4_exact_three_branches(tmp_path: Path) -> None:
    # 1. library_service.py: sort by rating ("2") and playing time ("3") with varied values
    svc = LibraryService(
        [
            VideoGame(title="G1", status=GameStatus.PLAYING, rating=9, playing_time=50),
            VideoGame(title="G2", status=GameStatus.PLAYING, rating=7, playing_time=150),
            VideoGame(title="G3", status=GameStatus.NOT_STARTED, rating=None, playing_time=0),
        ]
    )
    res2 = svc.list_and_sort_games("2")
    assert res2.ok is True and res2.lines is not None
    assert [line.split(" | ")[0] for line in res2.lines] == ["G1", "G2", "G3"]

    res3 = svc.list_and_sort_games("3")
    assert res3.ok is True and res3.lines is not None
    assert [line.split(" | ")[0] for line in res3.lines] == ["G2", "G1", "G3"]

    # 2. cli.py line 71: result.changed=True, storage.save() returns False, rollback_fn=None
    class FailSave(StorageManager):
        def save(self, games: list[VideoGame]) -> bool:
            return False

    cli_save_fail = LibraryCLI(
        storage=FailSave(tmp_path / "fail71.json"),
        input_fn=lambda _p: "0",
        output_fn=lambda _l: None,
    )
    mutated_res = LibraryService([]).add_game("NewGame")
    cli_save_fail._finalize_result(mutated_res, rollback_fn=None)

    # 3. cli.py option "11" on an empty library via run() and exit via "0"
    opt11_inputs = iter(["11", "0"])
    cli_opt11 = LibraryCLI(
        storage=StorageManager(tmp_path / "opt11.json"),
        input_fn=lambda _p: next(opt11_inputs),
        output_fn=lambda _l: None,
    )
    assert cli_opt11.run() == 0

    # 4. library_service.py lines 340-341: list_and_sort_games on an empty library
    empty_sort_res = LibraryService([]).list_and_sort_games("1")
    assert empty_sort_res.ok is True
    assert empty_sort_res.message == messages.MSG_LIBRARY_EMPTY
    assert empty_sort_res.lines == []

    # 5. cli.py line 294: exercise _handle_option across branches including "12" and non-"12"
    cli_branches = LibraryCLI(
        storage=StorageManager(tmp_path / "opt294.json"),
        input_fn=lambda _p: "0",
        output_fn=lambda _l: None,
    )
    cli_branches._handle_option("12")
    cli_branches._handle_option("0")
