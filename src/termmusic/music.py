"""A Python interface to the Music app."""

from __future__ import annotations

from dataclasses import dataclass

from termmusic import scripts
from termmusic.applescript import AppleScriptError, Runner, run_osascript
from termmusic.scripts import FIELD_SEP, NOT_RUNNING, RECORD_SEP, REPEAT_MODES


@dataclass(frozen=True)
class Track:
    persistent_id: str
    name: str
    artist: str
    album: str
    duration: float


@dataclass(frozen=True)
class PlayerStatus:
    running: bool
    state: str = "stopped"  # "playing", "paused" or "stopped"
    track: str = ""
    artist: str = ""
    album: str = ""
    position: float = 0.0
    duration: float = 0.0
    volume: int = 0
    shuffle: bool = False
    repeat: str = "off"

    @property
    def is_playing(self) -> bool:
        return self.running and self.state == "playing"


def _to_float(text: str) -> float:
    # Some locales print decimals with a comma; "missing value" becomes 0.
    try:
        return float(text.strip().replace(",", "."))
    except ValueError:
        return 0.0


def _to_int(text: str) -> int:
    return round(_to_float(text))


def parse_status(raw: str) -> PlayerStatus:
    if raw.strip() == NOT_RUNNING:
        return PlayerStatus(running=False)
    fields = raw.split(FIELD_SEP)
    if len(fields) != 9:
        raise AppleScriptError(f"unexpected status from Music: {raw!r}")
    state, track, artist, album, position, duration, volume, shuffle, repeat = fields
    return PlayerStatus(
        running=True,
        state=state.strip(),
        track=track,
        artist=artist,
        album=album,
        position=_to_float(position),
        duration=_to_float(duration),
        volume=_to_int(volume),
        shuffle=shuffle.strip() == "true",
        repeat=repeat.strip() if repeat.strip() in REPEAT_MODES else "off",
    )


def parse_playlists(raw: str) -> list[str]:
    return [name for name in raw.split(FIELD_SEP) if name]


def parse_tracks(raw: str) -> list[Track]:
    tracks = []
    for record in raw.split(RECORD_SEP):
        fields = record.split(FIELD_SEP)
        if len(fields) != 5:
            continue  # empty trailing record or malformed row
        persistent_id, name, artist, album, duration = fields
        tracks.append(Track(persistent_id, name, artist, album, _to_float(duration)))
    return tracks


def next_repeat_mode(mode: str) -> str:
    """off -> all -> one -> off"""
    index = REPEAT_MODES.index(mode) if mode in REPEAT_MODES else -1
    return REPEAT_MODES[(index + 1) % len(REPEAT_MODES)]


class MusicController:
    """Operates the Music app. ``runner`` can be replaced in tests."""

    def __init__(self, runner: Runner = run_osascript) -> None:
        self._run = runner

    def status(self) -> PlayerStatus:
        return parse_status(self._run(scripts.STATUS))

    def play_pause(self) -> None:
        self._run(scripts.PLAY_PAUSE)

    def next_track(self) -> None:
        self._run(scripts.NEXT_TRACK)

    def previous_track(self) -> None:
        self._run(scripts.PREVIOUS_TRACK)

    def set_volume(self, volume: int) -> int:
        volume = scripts.clamp_volume(volume)
        self._run(scripts.set_volume(volume))
        return volume

    def seek(self, seconds: float) -> None:
        self._run(scripts.seek(seconds))

    def set_shuffle(self, enabled: bool) -> None:
        self._run(scripts.set_shuffle(enabled))

    def set_repeat(self, mode: str) -> None:
        self._run(scripts.set_repeat(mode))

    def playlists(self) -> list[str]:
        return parse_playlists(self._run(scripts.PLAYLISTS))

    def play_playlist(self, name: str) -> None:
        self._run(scripts.play_playlist(name))

    def search(self, query: str, limit: int = 50) -> list[Track]:
        if not query.strip():
            return []
        return parse_tracks(self._run(scripts.search(query.strip(), limit)))

    def play_track(self, persistent_id: str) -> None:
        self._run(scripts.play_track(persistent_id))
