import pytest
from conftest import FakeController

from termmusic import __version__
from termmusic.applescript import AppleScriptError
from termmusic.cli import main
from termmusic.music import PlayerStatus


def test_version(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_status(capsys):
    controller = FakeController(
        status=PlayerStatus(running=True, state="playing", track="Yesterday", artist="The Beatles")
    )
    assert main(["status"], controller) == 0
    out = capsys.readouterr().out
    assert "▶ Yesterday" in out
    assert "The Beatles" in out


@pytest.mark.parametrize(
    "argv, call",
    [
        (["toggle"], ("play_pause",)),
        (["next"], ("next_track",)),
        (["prev"], ("previous_track",)),
        (["volume", "35"], ("set_volume", 35)),
        (["play", "Chill"], ("play_playlist", "Chill")),
    ],
)
def test_commands(argv, call):
    controller = FakeController()
    assert main(argv, controller) == 0
    assert controller.calls == [call]


def test_volume_without_level_prints_current(capsys):
    assert main(["volume"], FakeController()) == 0
    assert capsys.readouterr().out.strip() == "50"


def test_volume_out_of_range_is_rejected():
    with pytest.raises(SystemExit) as exc:
        main(["volume", "101"], FakeController())
    assert exc.value.code == 2


def test_playlists(capsys):
    assert main(["playlists"], FakeController()) == 0
    assert capsys.readouterr().out.splitlines() == ["Favorites", "Chill"]


def test_search(capsys):
    controller = FakeController()
    assert main(["search", "yester", "day"], controller) == 0
    assert controller.calls == [("search", "yester day")]
    assert "Yesterday — The Beatles  [2:05]" in capsys.readouterr().out


def test_search_without_results(capsys):
    assert main(["search", "zzz"], FakeController(tracks=[])) == 1
    assert "No songs found" in capsys.readouterr().err


def test_errors_are_reported(capsys):
    controller = FakeController(error=AppleScriptError("Music got an error"))
    assert main(["next"], controller) == 1
    assert "Music got an error" in capsys.readouterr().err
