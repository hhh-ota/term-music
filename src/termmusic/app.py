"""The Textual user interface."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Any

from rich.text import Text
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.widgets import Footer, Header, Input, Label, ListItem, ListView, Static

from termmusic.applescript import AppleScriptError
from termmusic.formatting import status_lines, track_line
from termmusic.music import MusicController, PlayerStatus, Track, next_repeat_mode

VOLUME_STEP = 5
SEEK_SECONDS = 10

_FAILED = object()


def render_status(status: PlayerStatus, width: int = 40) -> Text:
    lines = status_lines(status, width)
    text = Text(lines[0], style="bold")
    for line in lines[1:]:
        text.append("\n" + line)
    return text


class NowPlaying(Static):
    def show(self, status: PlayerStatus) -> None:
        self.update(render_status(status))


class PlaylistItem(ListItem):
    def __init__(self, name: str) -> None:
        super().__init__(Label(name, markup=False))
        self.playlist_name = name


class TrackItem(ListItem):
    def __init__(self, track: Track) -> None:
        super().__init__(Label(track_line(track), markup=False))
        self.track = track


class TermMusicApp(App):
    TITLE = "term-music"
    SUB_TITLE = "Apple Music in your terminal"

    CSS = """
    NowPlaying {
        height: auto;
        padding: 1 2;
        border: round $accent;
    }
    #body {
        height: 1fr;
    }
    #playlists-pane {
        width: 1fr;
        border: round $primary;
    }
    #search-pane {
        width: 2fr;
        border: round $primary;
    }
    .pane-title {
        text-style: bold;
        padding: 0 1;
    }
    """

    BINDINGS = [
        Binding("space", "play_pause", "Play/Pause"),
        Binding("n", "next_track", "Next"),
        Binding("p", "previous_track", "Prev"),
        Binding("plus,equals_sign", "volume(5)", "Vol+"),
        Binding("minus", "volume(-5)", "Vol-"),
        Binding("left", "seek(-10)", "-10s", show=False),
        Binding("right", "seek(10)", "+10s", show=False),
        Binding("s", "toggle_shuffle", "Shuffle"),
        Binding("r", "cycle_repeat", "Repeat"),
        Binding("slash", "focus_search", "Search"),
        Binding("escape", "focus_playlists", "Playlists", show=False),
        Binding("q", "quit", "Quit"),
    ]

    def __init__(self, controller: MusicController | None = None, poll_interval: float = 1.0):
        super().__init__()
        self.controller = controller or MusicController()
        self.poll_interval = poll_interval
        self.status = PlayerStatus(running=False)
        self._last_error: str | None = None

    def compose(self) -> ComposeResult:
        yield Header()
        yield NowPlaying(render_status(self.status), id="now-playing")
        with Horizontal(id="body"):
            with Vertical(id="playlists-pane"):
                yield Label("Playlists", classes="pane-title")
                yield ListView(id="playlists")
            with Vertical(id="search-pane"):
                yield Input(placeholder="Search your library (press / )", id="search")
                yield ListView(id="results")
        yield Footer()

    async def on_mount(self) -> None:
        await self.refresh_status()
        await self.load_playlists()
        self.set_interval(self.poll_interval, self.refresh_status)
        self.query_one("#playlists", ListView).focus()

    # --- talking to Music ---------------------------------------------------

    async def _call(self, func: Callable[..., Any], *args: Any, quiet: bool = False) -> Any:
        """Run a blocking controller call in a thread and report errors in the UI."""
        try:
            result = await asyncio.to_thread(func, *args)
        except AppleScriptError as exc:
            message = str(exc)
            if not quiet or message != self._last_error:
                self.notify(message, title="Apple Music", severity="error")
            self._last_error = message
            return _FAILED
        self._last_error = None
        return result

    async def _command(self, func: Callable[..., Any], *args: Any) -> None:
        if await self._call(func, *args) is not _FAILED:
            await self.refresh_status()

    async def refresh_status(self) -> None:
        status = await self._call(self.controller.status, quiet=True)
        if status is _FAILED:
            return
        self.status = status
        self.query_one(NowPlaying).show(status)

    async def load_playlists(self) -> None:
        if not self.status.running:
            return  # listing playlists would launch Music; wait until it is running
        names = await self._call(self.controller.playlists)
        if names is _FAILED:
            return
        playlists = self.query_one("#playlists", ListView)
        await playlists.clear()
        await playlists.extend(PlaylistItem(name) for name in names)
        if names:
            playlists.index = 0

    # --- actions ------------------------------------------------------------

    async def action_play_pause(self) -> None:
        was_running = self.status.running
        await self._command(self.controller.play_pause)
        if not was_running and self.status.running:
            await self.load_playlists()

    async def action_next_track(self) -> None:
        await self._command(self.controller.next_track)

    async def action_previous_track(self) -> None:
        await self._command(self.controller.previous_track)

    async def action_volume(self, step: int) -> None:
        await self._command(self.controller.set_volume, self.status.volume + step)

    async def action_seek(self, seconds: float) -> None:
        await self._command(self.controller.seek, seconds)

    async def action_toggle_shuffle(self) -> None:
        await self._command(self.controller.set_shuffle, not self.status.shuffle)

    async def action_cycle_repeat(self) -> None:
        await self._command(self.controller.set_repeat, next_repeat_mode(self.status.repeat))

    def action_focus_search(self) -> None:
        self.query_one("#search", Input).focus()

    def action_focus_playlists(self) -> None:
        self.query_one("#playlists", ListView).focus()

    # --- events -------------------------------------------------------------

    async def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id != "search":
            return
        tracks = await self._call(self.controller.search, event.value)
        if tracks is _FAILED:
            return
        results = self.query_one("#results", ListView)
        await results.clear()
        await results.extend(TrackItem(track) for track in tracks)
        if tracks:
            results.index = 0
            results.focus()
        else:
            self.notify(f"No songs found for {event.value!r}")

    async def on_list_view_selected(self, event: ListView.Selected) -> None:
        item = event.item
        if isinstance(item, PlaylistItem):
            await self._command(self.controller.play_playlist, item.playlist_name)
        elif isinstance(item, TrackItem):
            await self._command(self.controller.play_track, item.track.persistent_id)
