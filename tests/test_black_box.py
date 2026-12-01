from __future__ import annotations

import io
import json
from pathlib import Path

from video_game_library import messages
from video_game_library.cli import LibraryCLI, main
from video_game_library.storage import StorageManager


def run_cli(storage_path: Path, inputs: list[str]) -> tuple[int, str]:
    stdin_buf = io.StringIO("".join(f"{line}\n" for line in inputs))
    stdout_buf = io.StringIO()
    code = main([str(storage_path)], stdin=stdin_buf, stdout=stdout_buf)
    return code, stdout_buf.getvalue()


def test_general_menu_and_strict_integers(tmp_path: Path) -> None:
    db = tmp_path / "library.json"
    code, out = run_cli(
        db,
        [
            "",
            "01",
            " 1 ",
            "  Celeste  ",
            "7",
            "Celeste",
            "7.5",
            "7",
            "Celeste",
            "+7",
            "7",
            "Celeste",
            "1e3",
            "7",
            "Celeste",
            "seven",
            "0",
        ],
    )
    assert code == 0
    assert out.count(messages.ERR_INVALID_MENU_OPTION) == 2
    assert out.count(messages.ERR_PLAYING_TIME_NOT_INT) == 4
    assert out.strip().endswith(messages.MSG_GOODBYE)

    data = json.loads(db.read_text(encoding="utf-8"))
    assert data["games"][0]["title"] == "Celeste"
    assert data["games"][0]["playing_time"] == 0
    assert data["games"][0]["status"] == "Not started"


def test_fr01_fr02_fr03_crud_and_confirmations(tmp_path: Path) -> None:
    db = tmp_path / "library.json"
    code, out = run_cli(
        db,
        [
            "1",
            "   ",
            "1",
            "a" * 101,
            "1",
            "Hades",
            "1",
            "HADES",
            "2",
            "Missing",
            "2",
            "hades",
            "   ",
            "2",
            "hades",
            "Hades",
            "2",
            "hades",
            "hades",
            "3",
            "hades",
            "maybe",
            "3",
            "hades",
            "n",
            "3",
            "hades",
            "y",
            "0",
        ],
    )
    assert code == 0
    assert messages.ERR_TITLE_EMPTY in out
    assert messages.ERR_TITLE_TOO_LONG in out
    assert messages.MSG_GAME_ADDED in out
    assert messages.ERR_TITLE_DUPLICATE in out
    assert messages.ERR_GAME_NOT_FOUND in out
    assert messages.MSG_GAME_RENAMED in out
    assert messages.MSG_TITLE_UNCHANGED in out
    assert messages.ERR_INVALID_YN in out
    assert messages.MSG_OPERATION_CANCELLED in out
    assert messages.MSG_GAME_REMOVED in out

    data = json.loads(db.read_text(encoding="utf-8"))
    assert data["games"] == []


def test_fr04_fr05_tags_and_30_char_rule_on_remove(tmp_path: Path) -> None:
    db = tmp_path / "library.json"
    over_30 = "t" * 35
    code, out = run_cli(
        db,
        [
            "1",
            "Celeste",
            "1",
            "Dead Cells",
            "4",
            "Celeste",
            "Indie",
            "4",
            "Celeste",
            "indie",
            "4",
            "Celeste",
            "",
            "4",
            "Celeste",
            over_30,
            "4",
            "Dead Cells",
            "Indie",
            "5",
            "Celeste",
            "",
            "5",
            "Celeste",
            over_30,
            "5",
            "Celeste",
            "INDIE",
            "0",
        ],
    )
    assert code == 0
    assert messages.MSG_TAG_ADDED in out
    assert messages.ERR_TAG_DUPLICATE in out
    assert messages.ERR_TAG_EMPTY in out
    assert messages.ERR_TAG_TOO_LONG in out
    assert messages.ERR_TAG_NOT_ASSIGNED in out
    assert messages.MSG_TAG_REMOVED in out

    data = json.loads(db.read_text(encoding="utf-8"))
    by_title = {g["title"]: g for g in data["games"]}
    assert by_title["Celeste"]["tags"] == []
    assert by_title["Dead Cells"]["tags"] == ["Indie"]


def test_fr06_fr07_fr08_fr09_states_time_rating_and_favourites(
    tmp_path: Path,
) -> None:
    db = tmp_path / "library.json"
    code, out = run_cli(
        db,
        [
            "1",
            "Celeste",
            "4",
            "Celeste",
            "Platformer",
            "9",
            "Celeste",
            "1",
            "9",
            "Celeste",
            "1",
            "9",
            "Celeste",
            "invalid",
            "6",
            "Celeste",
            "Playing",
            "6",
            "Celeste",
            "Completed",
            "8",
            "Celeste",
            "7",
            "Celeste",
            "0",
            "7",
            "Celeste",
            "-5",
            "7",
            "Celeste",
            "1441",
            "7",
            "Celeste",
            "1440",
            "8",
            "Celeste",
            "-1",
            "8",
            "Celeste",
            "11",
            "8",
            "Celeste",
            "0",
            "8",
            "Celeste",
            "10",
            "6",
            "Celeste",
            "Completed",
            "7",
            "Celeste",
            "6",
            "Celeste",
            "Not started",
            "n",
            "6",
            "Celeste",
            "Not started",
            "y",
            "9",
            "Celeste",
            "2",
            "9",
            "Celeste",
            "2",
            "0",
        ],
    )
    assert code == 0
    assert messages.MSG_ADDED_TO_FAVOURITES in out
    assert messages.MSG_ALREADY_FAVOURITE in out
    assert messages.ERR_INVALID_FAVOURITE_OPTION in out
    assert messages.ERR_START_WITH_PLAYING_TIME in out
    assert messages.ERR_INVALID_STATUS_TRANSITION in out
    assert messages.ERR_RATE_UNSTARTED_GAME in out
    assert messages.ERR_SESSION_DURATION_RANGE in out
    assert messages.MSG_PLAYING_TIME_REGISTERED in out
    assert messages.ERR_RATING_RANGE in out
    assert messages.MSG_NO_RATING_TO_REMOVE in out
    assert messages.MSG_GAME_RATED in out
    assert messages.MSG_STATUS_UPDATED in out
    assert messages.ERR_REGISTER_TIME_REQUIRES_PLAYING in out
    assert messages.MSG_PROGRESS_RESET in out
    assert messages.MSG_REMOVED_FROM_FAVOURITES in out
    assert messages.MSG_NOT_FAVOURITE in out

    data = json.loads(db.read_text(encoding="utf-8"))
    celeste = data["games"][0]
    assert celeste["status"] == "Not started"
    assert celeste["playing_time"] == 0
    assert celeste["rating"] is None
    assert celeste["tags"] == ["Platformer"]
    assert celeste["favourite"] is False


def test_fr07_max_accumulated_time_boundary(tmp_path: Path) -> None:
    db = tmp_path / "library.json"
    db.write_text(
        json.dumps(
            {
                "games": [
                    {
                        "title": "Grind Game",
                        "tags": [],
                        "status": "Playing",
                        "rating": None,
                        "playing_time": 99000,
                        "favourite": False,
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    code, out = run_cli(
        db,
        [
            "7",
            "Grind Game",
            "1200",
            "7",
            "Grind Game",
            "1000",
            "0",
        ],
    )
    assert code == 0
    assert messages.ERR_MAX_PLAYING_TIME_EXCEEDED in out
    assert messages.MSG_PLAYING_TIME_REGISTERED in out
    data = json.loads(db.read_text(encoding="utf-8"))
    assert data["games"][0]["playing_time"] == 100000


def test_fr10_fr11_fr12_search_sort_and_statistics(tmp_path: Path) -> None:
    db = tmp_path / "library.json"
    code, out = run_cli(db, ["11", "12", "0"])
    assert code == 0
    assert messages.MSG_LIBRARY_EMPTY in out
    assert messages.MSG_LIBRARY_EMPTY_STATS in out

    db.write_text(
        json.dumps(
            {
                "games": [
                    {
                        "title": "Zelda",
                        "tags": ["Adventure"],
                        "status": "Completed",
                        "rating": 8,
                        "playing_time": 200,
                        "favourite": True,
                    },
                    {
                        "title": "Alpha",
                        "tags": ["Adventure"],
                        "status": "Playing",
                        "rating": 8,
                        "playing_time": 200,
                        "favourite": False,
                    },
                    {
                        "title": "Beta",
                        "tags": ["Puzzle"],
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

    code, out = run_cli(
        db,
        [
            "10",
            "",
            "",
            "",
            "",
            "",
            "10",
            "alpha",
            "adv",
            "Playing",
            "8",
            "N",
            "11",
            "9",
            "11",
            "2",
            "12",
            "0",
        ],
    )
    assert code == 0
    assert messages.ERR_NO_SEARCH_CRITERIA in out
    assert (
        "Alpha | Status: Playing | Rating: 8 | Playing time: 200 min | "
        "Favourite: No | Tags: Adventure"
    ) in out
    assert messages.ERR_INVALID_SORT_OPTION in out
    assert "Completion percentage: 33.33%" in out
    assert "Total playing time: 400 minutes" in out
    assert "Average rating: 8.00" in out
    assert "Favourites: 1" in out
    assert "Most played game: Alpha, Zelda" in out


def test_fr12_rounding_half_up_and_na_cases(tmp_path: Path) -> None:
    db = tmp_path / "library.json"
    # 8 games with ratings [8,8,8,8,8,8,8,9] -> sum = 65, avg = 65/8 = 8.125 -> 8.13 (ROUND_HALF_UP)
    db.write_text(
        json.dumps(
            {
                "games": [
                    {
                        "title": f"Game{i}",
                        "tags": [],
                        "status": "Playing",
                        "rating": 9 if i == 7 else 8,
                        "playing_time": 10,
                        "favourite": False,
                    }
                    for i in range(8)
                ]
            }
        ),
        encoding="utf-8",
    )
    code, out = run_cli(db, ["12", "0"])
    assert code == 0
    assert "Average rating: 8.13" in out

    # Unstarted games with 0 playing time -> Most played game: N/A
    db.write_text(
        json.dumps(
            {
                "games": [
                    {
                        "title": "Unplayed1",
                        "tags": [],
                        "status": "Not started",
                        "rating": None,
                        "playing_time": 0,
                        "favourite": False,
                    },
                    {
                        "title": "Unplayed2",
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
    code2, out2 = run_cli(db, ["12", "0"])
    assert code2 == 0
    assert messages.MSG_MOST_PLAYED_NA in out2


def test_fr14_persistence_errors_rollback_and_restart_without_exit(
    tmp_path: Path,
) -> None:
    db = tmp_path / "library.json"

    # Missing file
    code, out = run_cli(db, ["1", "Ori", "0"])
    assert code == 0
    assert messages.MSG_NO_SAVED_LIBRARY in out

    # Restart without selecting Exit (EOF) preserves saved state
    stdin_eof = io.StringIO("1\nDead Cells\n")
    stdout_eof = io.StringIO()
    try:
        main([str(db)], stdin=stdin_eof, stdout=stdout_eof)
    except EOFError:
        pass

    code2, out2 = run_cli(db, ["11", "1", "0"])
    assert code2 == 0
    assert messages.MSG_LIBRARY_LOADED in out2
    assert "Dead Cells" in out2

    # Invalid JSON data at startup
    db.write_text("{corrupt", encoding="utf-8")
    code_bad, out_bad = run_cli(db, [])
    assert code_bad == 1
    assert messages.ERR_SAVED_DATA_INVALID in out_bad

    # Read error when path is a directory
    dir_path = tmp_path / "as_dir"
    dir_path.mkdir()
    code_err, out_err = run_cli(dir_path, [])
    assert code_err == 1
    assert messages.ERR_UNABLE_TO_LOAD in out_err

    # Save failure rollback
    db.write_text(
        json.dumps(
            {
                "games": [
                    {
                        "title": "KeepMe",
                        "tags": [],
                        "status": "Not started",
                        "rating": None,
                        "playing_time": 0,
                        "favourite": False,
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    class FailingStorage(StorageManager):
        def save(self, games):  # type: ignore[override]
            return False

    lines_in = iter(["1", "ShouldNotPersist", "0"])
    lines_out: list[str] = []
    cli = LibraryCLI(
        storage=FailingStorage(db),
        input_fn=lambda _p: next(lines_in),
        output_fn=lines_out.append,
    )
    assert cli.run() == 0
    assert messages.ERR_UNABLE_TO_SAVE in lines_out
    data = json.loads(db.read_text(encoding="utf-8"))
    assert [g["title"] for g in data["games"]] == ["KeepMe"]


def test_section4_hollow_knight_end_to_end(tmp_path: Path) -> None:
    db = tmp_path / "library.json"
    script = [
        "1",
        "Hollow Knight",
        "4",
        "Hollow Knight",
        "Metroidvania",
        "4",
        "Hollow Knight",
        "PC",
        "4",
        "Hollow Knight",
        "Single-player",
        "7",
        "Hollow Knight",
        "120",
        "8",
        "Hollow Knight",
        "9",
        "9",
        "Hollow Knight",
        "1",
        "7",
        "Hollow Knight",
        "180",
        "6",
        "Hollow Knight",
        "Completed",
        "10",
        "",
        "metro",
        "Completed",
        "8",
        "",
        "0",
    ]
    code, out = run_cli(db, script)
    assert code == 0
    expected_line = (
        "Hollow Knight | Status: Completed | Rating: 9 | "
        "Playing time: 300 min | Favourite: Yes | "
        "Tags: Metroidvania, PC, Single-player"
    )
    assert expected_line in out

    # Restart and verify persistence
    code2, out2 = run_cli(db, ["11", "1", "0"])
    assert code2 == 0
    assert messages.MSG_LIBRARY_LOADED in out2
    assert expected_line in out2
