import math

import pytest

from termmusic.formatting import format_time, progress_bar, status_lines, track_line
from termmusic.music import PlayerStatus, Track


@pytest.mark.parametrize(
    "seconds, expected",
    [
        (0, "0:00"),
        (5.9, "0:05"),
        (65, "1:05"),
        (3600, "1:00:00"),
        (3725, "1:02:05"),
        (-3, "0:00"),
        (math.nan, "0:00"),
        (math.inf, "0:00"),
    ],
)
def test_format_time(seconds, expected):
    assert format_time(seconds) == expected


def test_progress_bar():
    assert progress_bar(0, 100, 10) == "─" * 10
    assert progress_bar(50, 100, 10) == "━" * 5 + "─" * 5
    assert progress_bar(500, 100, 10) == "━" * 10
    assert progress_bar(10, 0, 4) == "────"


def test_progress_bar_width_must_be_positive():
    with pytest.raises(ValueError):
        progress_bar(1, 2, 0)


def test_status_lines_not_running():
    assert "not running" in status_lines(PlayerStatus(running=False))[0]


def test_status_lines_playing():
    status = PlayerStatus(
        running=True,
        state="playing",
        track="Yesterday",
        artist="The Beatles",
        album="Help!",
        position=60,
        duration=120,
        volume=30,
        shuffle=True,
        repeat="one",
    )
    title, subtitle, progress, settings = status_lines(status, width=10)
    assert title == "▶ Yesterday"
    assert subtitle == "The Beatles — Help!"
    assert progress == "1:00 ━━━━━───── 2:00"
    assert settings == "Volume 30%   Shuffle on   Repeat one"


def test_status_lines_stopped():
    title, subtitle, *_ = status_lines(PlayerStatus(running=True, state="stopped"))
    assert title == "■ Nothing playing"
    assert subtitle == ""


def test_track_line():
    assert track_line(Track("1", "Yesterday", "The Beatles", "Help!", 125)) == (
        "Yesterday — The Beatles  [2:05]"
    )
    assert track_line(Track("2", "Untitled", "", "", 0)) == "Untitled  [0:00]"
