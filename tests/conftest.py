from __future__ import annotations

import pytest

from termmusic.music import PlayerStatus, Track
from termmusic.scripts import FIELD_SEP


def status_output(
    state="playing",
    track="Song",
    artist="Artist",
    album="Album",
    position="12.5",
    duration="200.0",
    volume="40",
    shuffle="false",
    repeat="off",
) -> str:
    return FIELD_SEP.join(
        [state, track, artist, album, position, duration, volume, shuffle, repeat]
    )


class FakeRunner:
    """Records AppleScripts instead of running them."""

    def __init__(self, outputs=None, error=None):
        self.outputs = list(outputs or [])
        self.error = error
        self.scripts: list[str] = []

    def __call__(self, script: str) -> str:
        self.scripts.append(script)
        if self.error is not None:
            raise self.error
        return self.outputs.pop(0) if self.outputs else ""


class FakeController:
    """Stands in for MusicController in UI and CLI tests."""

    def __init__(self, status=None, playlists=None, tracks=None, error=None):
        self.current = status or PlayerStatus(running=True, state="paused", volume=50)
        self._playlists = playlists if playlists is not None else ["Favorites", "Chill"]
        self._tracks = (
            tracks
            if tracks is not None
            else [Track("ID1", "Yesterday", "The Beatles", "Help!", 125.0)]
        )
        self.error = error
        self.calls: list[tuple] = []

    def _record(self, *call):
        self.calls.append(call)
        if self.error is not None:
            raise self.error

    def status(self):
        if self.error is not None:
            raise self.error
        return self.current

    def play_pause(self):
        self._record("play_pause")

    def next_track(self):
        self._record("next_track")

    def previous_track(self):
        self._record("previous_track")

    def set_volume(self, volume):
        self._record("set_volume", volume)
        return volume

    def seek(self, seconds):
        self._record("seek", seconds)

    def set_shuffle(self, enabled):
        self._record("set_shuffle", enabled)

    def set_repeat(self, mode):
        self._record("set_repeat", mode)

    def playlists(self):
        self._record("playlists")
        return self._playlists

    def play_playlist(self, name):
        self._record("play_playlist", name)

    def search(self, query, limit=50):
        self._record("search", query)
        return self._tracks

    def play_track(self, persistent_id):
        self._record("play_track", persistent_id)


@pytest.fixture
def fake_controller():
    return FakeController()
