"""Command line entry point. Without a subcommand the TUI is opened."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from termmusic import __version__
from termmusic.applescript import AppleScriptError
from termmusic.formatting import status_lines, track_line
from termmusic.music import MusicController


def _volume(text: str) -> int:
    value = int(text)
    if not 0 <= value <= 100:
        raise argparse.ArgumentTypeError("volume must be between 0 and 100")
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="term-music",
        description="Operate Apple Music from your terminal. "
        "Run without a command to open the text user interface.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", metavar="COMMAND")
    sub.add_parser("tui", help="open the text user interface (default)")
    sub.add_parser("status", help="show what is playing")
    sub.add_parser("toggle", help="play or pause")
    sub.add_parser("next", help="skip to the next track")
    sub.add_parser("prev", help="go back to the previous track")
    volume = sub.add_parser("volume", help="show or set the volume")
    volume.add_argument("level", nargs="?", type=_volume, help="new volume (0-100)")
    sub.add_parser("playlists", help="list your playlists")
    play = sub.add_parser("play", help="play a playlist")
    play.add_argument("playlist", help="playlist name")
    search = sub.add_parser("search", help="search songs in your library")
    search.add_argument("query", nargs="+", help="words to search for")
    search.add_argument("--limit", type=int, default=20, help="maximum results (default: 20)")
    return parser


def run_tui(controller: MusicController) -> int:  # pragma: no cover - interactive
    from termmusic.app import TermMusicApp

    TermMusicApp(controller).run()
    return 0


def main(argv: Sequence[str] | None = None, controller: MusicController | None = None) -> int:
    args = build_parser().parse_args(argv)
    controller = controller or MusicController()
    if args.command in (None, "tui"):
        return run_tui(controller)
    try:
        if args.command == "status":
            print("\n".join(line for line in status_lines(controller.status()) if line))
        elif args.command == "toggle":
            controller.play_pause()
        elif args.command == "next":
            controller.next_track()
        elif args.command == "prev":
            controller.previous_track()
        elif args.command == "volume":
            if args.level is None:
                print(controller.status().volume)
            else:
                controller.set_volume(args.level)
        elif args.command == "playlists":
            for name in controller.playlists():
                print(name)
        elif args.command == "play":
            controller.play_playlist(args.playlist)
        elif args.command == "search":
            tracks = controller.search(" ".join(args.query), args.limit)
            if not tracks:
                print("No songs found.", file=sys.stderr)
                return 1
            for track in tracks:
                print(track_line(track))
    except AppleScriptError as exc:
        print(f"term-music: {exc}", file=sys.stderr)
        return 1
    return 0
