from __future__ import annotations

import sys

from video_game_library.cli import main as cli_main


def run_app() -> int:
    return cli_main()


if __name__ == "__main__":
    raise SystemExit(run_app())
