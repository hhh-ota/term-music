"""Text formatting shared by the TUI and the command line."""

from __future__ import annotations

import math
import os

from termmusic.music import PlayerStatus, Track

STATE_ICONS = {"playing": "▶", "paused": "⏸", "stopped": "■", "fast forwarding": "⏩", "rewinding": "⏪"}


def format_time(seconds: float) -> str:
    """Format seconds as ``m:ss`` (or ``h:mm:ss`` for an hour or more)."""
    if not math.isfinite(seconds) or seconds < 0:
        seconds = 0
    minutes, secs = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def progress_bar(position: float, duration: float, width: int = 30) -> str:
    if width < 1:
        raise ValueError("width must be at least 1")
    if duration <= 0:
        return "─" * width
    ratio = max(0.0, min(1.0, position / duration))
    filled = round(ratio * width)
    return "━" * filled + "─" * (width - filled)


def status_lines(status: PlayerStatus, width: int = 30) -> list[str]:
    if not status.running:
        return ["Apple Music is not running.", "Press space (or run `term-music toggle`) to start."]
    icon = STATE_ICONS.get(status.state, "?")
    if status.state == "stopped" or not status.track:
        title = f"{icon} Nothing playing"
        subtitle = ""
    else:
        title = f"{icon} {status.track}"
        subtitle = " — ".join(part for part in (status.artist, status.album) if part)
    progress = (
        f"{format_time(status.position)} {progress_bar(status.position, status.duration, width)} "
        f"{format_time(status.duration)}"
    )
    settings = (
        f"Volume {status.volume}%   Shuffle {'on' if status.shuffle else 'off'}   "
        f"Repeat {status.repeat}"
    )
    return [title, subtitle, progress, settings]


def track_line(track: Track) -> str:
    parts = [track.name]
    if track.artist:
        parts.append(track.artist)
    return f"{' — '.join(parts)}  [{format_time(track.duration)}]"
