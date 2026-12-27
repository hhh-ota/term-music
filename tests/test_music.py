import pytest
from conftest import FakeRunner, status_output

from termmusic import scripts
from termmusic.applescript import AppleScriptError
from termmusic.music import (
    MusicController,
    PlayerStatus,
    Track,
    next_repeat_mode,
    parse_playlists,
    parse_status,
    parse_tracks,
)
from termmusic.scripts import FIELD_SEP, RECORD_SEP


def test_parse_status_not_running():
    status = parse_status("not-running")
    assert status == PlayerStatus(running=False)
    assert not status.is_playing


def test_parse_status_playing():
    status = parse_status(status_output(shuffle="true", repeat="all"))
    assert status.running and status.is_playing
    assert (status.track, status.artist, status.album) == ("Song", "Artist", "Album")
    assert status.position == 12.5
    assert status.duration == 200.0
    assert status.volume == 40
    assert status.shuffle is True
    assert status.repeat == "all"


def test_parse_status_with_comma_decimals_and_missing_values():
    status = parse_status(status_output(position="12,5", duration="missing value"))
    assert status.position == 12.5
    assert status.duration == 0.0


def test_parse_status_unknown_repeat_falls_back_to_off():
    assert parse_status(status_output(repeat="weird")).repeat == "off"


def test_parse_status_rejects_garbage():
    with pytest.raises(AppleScriptError):
        parse_status("something unexpected")


def test_parse_playlists():
    assert parse_playlists(FIELD_SEP.join(["Library", "Chill", "Work"])) == [
        "Library",
        "Chill",
        "Work",
    ]
    assert parse_playlists("") == []


def test_parse_tracks_skips_malformed_rows():
    row = FIELD_SEP.join(["ID1", "Yesterday", "The Beatles", "Help!", "125.5"])
    raw = row + RECORD_SEP + "broken" + RECORD_SEP
    assert parse_tracks(raw) == [Track("ID1", "Yesterday", "The Beatles", "Help!", 125.5)]
    assert parse_tracks("") == []


@pytest.mark.parametrize(
    "mode, expected", [("off", "all"), ("all", "one"), ("one", "off"), ("?", "off")]
)
def test_next_repeat_mode(mode, expected):
    assert next_repeat_mode(mode) == expected


def test_controller_status():
    runner = FakeRunner([status_output(state="paused")])
    status = MusicController(runner).status()
    assert status.state == "paused"
    assert runner.scripts == [scripts.STATUS]


@pytest.mark.parametrize(
    "method, args, expected",
    [
        ("play_pause", (), scripts.PLAY_PAUSE),
        ("next_track", (), scripts.NEXT_TRACK),
        ("previous_track", (), scripts.PREVIOUS_TRACK),
        ("seek", (10,), scripts.seek(10)),
        ("set_shuffle", (True,), scripts.set_shuffle(True)),
        ("set_repeat", ("one",), scripts.set_repeat("one")),
        ("play_playlist", ("Chill",), scripts.play_playlist("Chill")),
        ("play_track", ("ID1",), scripts.play_track("ID1")),
    ],
)
def test_controller_commands_send_scripts(method, args, expected):
    runner = FakeRunner()
    getattr(MusicController(runner), method)(*args)
    assert runner.scripts == [expected]


def test_controller_set_volume_clamps():
    runner = FakeRunner()
    assert MusicController(runner).set_volume(150) == 100
    assert runner.scripts == [scripts.set_volume(100)]


def test_controller_playlists():
    runner = FakeRunner([FIELD_SEP.join(["A", "B"])])
    assert MusicController(runner).playlists() == ["A", "B"]


def test_controller_search():
    row = FIELD_SEP.join(["ID9", "Let It Be", "The Beatles", "Let It Be", "243"])
    runner = FakeRunner([row + RECORD_SEP])
    tracks = MusicController(runner).search("  let it be ")
    assert [t.name for t in tracks] == ["Let It Be"]
    assert 'for "let it be"' in runner.scripts[0]


def test_controller_search_with_blank_query_does_nothing():
    runner = FakeRunner()
    assert MusicController(runner).search("   ") == []
    assert runner.scripts == []


def test_controller_propagates_errors():
    runner = FakeRunner(error=AppleScriptError("Music got an error"))
    with pytest.raises(AppleScriptError):
        MusicController(runner).next_track()
