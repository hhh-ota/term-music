"""AppleScript sources sent to the Music app.

Scripts that return several values join them with ASCII control characters
(unit separator between fields, record separator between rows), which never
appear in track or playlist names.
"""

from __future__ import annotations

from termmusic.applescript import quote

FIELD_SEP = chr(31)
RECORD_SEP = chr(30)

NOT_RUNNING = "not-running"

REPEAT_MODES = ("off", "all", "one")

MAX_VOLUME = 100


def _tell(body: str) -> str:
    return f'tell application "Music"\n{body}\nend tell'


# Returns 9 fields: state, name, artist, album, position, duration, volume, shuffle, repeat.
# It checks first whether Music is running so that polling never launches the app.
STATUS = f"""\
if application "Music" is not running then return "{NOT_RUNNING}"
set sep to character id 31
tell application "Music"
    set playerState to player state as string
    set vol to sound volume as string
    set sh to shuffle enabled as string
    set rp to song repeat as string
    set trackName to ""
    set trackArtist to ""
    set trackAlbum to ""
    set pos to "0"
    set dur to "0"
    if playerState is not "stopped" then
        try
            set t to current track
            set trackName to name of t
            set trackArtist to artist of t
            set trackAlbum to album of t
            set dur to (duration of t) as string
        end try
        try
            set pos to player position as string
        end try
    end if
    return playerState & sep & trackName & sep & trackArtist & sep & trackAlbum ¬
        & sep & pos & sep & dur & sep & vol & sep & sh & sep & rp
end tell"""

PLAY_PAUSE = _tell("playpause")
NEXT_TRACK = _tell("next track")
PREVIOUS_TRACK = _tell("previous track")

PLAYLISTS = """\
set sep to character id 31
tell application "Music"
    set playlistNames to name of user playlists
end tell
set AppleScript's text item delimiters to sep
set out to playlistNames as text
set AppleScript's text item delimiters to ""
return out"""


def clamp_volume(volume: int) -> int:
    return max(0, min(MAX_VOLUME, int(volume)))


def set_volume(volume: int) -> str:
    return _tell(f"set sound volume to {clamp_volume(volume)}")


def seek(seconds: float) -> str:
    """Move the playback position by ``seconds`` (negative goes back)."""
    return _tell(
        f"set newPosition to (player position) + ({float(seconds)})\n"
        "if newPosition < 0 then set newPosition to 0\n"
        "set player position to newPosition"
    )


def set_shuffle(enabled: bool) -> str:
    return _tell(f"set shuffle enabled to {'true' if enabled else 'false'}")


def set_repeat(mode: str) -> str:
    if mode not in REPEAT_MODES:
        raise ValueError(f"repeat mode must be one of {', '.join(REPEAT_MODES)}: {mode!r}")
    return _tell(f"set song repeat to {mode}")


def play_playlist(name: str) -> str:
    return _tell(f"play user playlist {quote(name)}")


def play_track(persistent_id: str) -> str:
    return _tell(
        f"play (first track of library playlist 1 whose persistent ID is {quote(persistent_id)})"
    )


def search(query: str, limit: int = 50) -> str:
    """Search songs in the library; each row is id, name, artist, album, duration."""
    if limit < 1:
        raise ValueError("limit must be at least 1")
    return f"""\
set sep to character id 31
set rs to character id 30
tell application "Music"
    set found to search library playlist 1 for {quote(query)} only songs
    if class of found is not list then return ""
    set out to ""
    set n to 0
    repeat with t in found
        set n to n + 1
        if n > {int(limit)} then exit repeat
        set out to out & (persistent ID of t) & sep & (name of t) & sep & (artist of t) ¬
            & sep & (album of t) & sep & ((duration of t) as string) & rs
    end repeat
    return out
end tell"""
