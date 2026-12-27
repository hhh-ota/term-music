"""Drive the Textual app headlessly with a fake controller."""

import asyncio

from conftest import FakeController
from textual.widgets import Input, ListView

from termmusic.app import NowPlaying, PlaylistItem, TermMusicApp, TrackItem, render_status
from termmusic.applescript import AppleScriptError
from termmusic.music import PlayerStatus


def run(coro):
    return asyncio.run(coro)


def make_app(controller):
    return TermMusicApp(controller, poll_interval=60)


def test_render_status_first_line_is_bold():
    text = render_status(PlayerStatus(running=True, state="playing", track="[not markup]"))
    assert text.plain.startswith("▶ [not markup]")


def test_startup_shows_status_and_playlists():
    controller = FakeController(
        status=PlayerStatus(running=True, state="playing", track="Yesterday", volume=50)
    )

    async def scenario():
        app = make_app(controller)
        async with app.run_test() as pilot:
            await pilot.pause()
            items = app.query_one("#playlists", ListView).query(PlaylistItem)
            assert [item.playlist_name for item in items] == ["Favorites", "Chill"]
            assert "Yesterday" in app.query_one(NowPlaying).render().plain

    run(scenario())


def test_playlists_are_not_loaded_when_music_is_closed():
    controller = FakeController(status=PlayerStatus(running=False))

    async def scenario():
        app = make_app(controller)
        async with app.run_test() as pilot:
            await pilot.pause()
            assert ("playlists",) not in controller.calls

    run(scenario())


def test_keyboard_controls():
    controller = FakeController(
        status=PlayerStatus(running=True, state="playing", volume=50, shuffle=False, repeat="off")
    )

    async def scenario():
        app = make_app(controller)
        async with app.run_test() as pilot:
            await pilot.press("space", "n", "p", "plus", "minus", "right", "left", "s", "r")
            await pilot.pause()

    run(scenario())
    assert controller.calls[1:] == [
        ("play_pause",),
        ("next_track",),
        ("previous_track",),
        ("set_volume", 55),
        ("set_volume", 45),
        ("seek", 10),
        ("seek", -10),
        ("set_shuffle", True),
        ("set_repeat", "all"),
    ]


def test_select_playlist_plays_it():
    controller = FakeController()

    async def scenario():
        app = make_app(controller)
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("down", "enter")
            await pilot.pause()

    run(scenario())
    assert ("play_playlist", "Chill") in controller.calls


def test_search_and_play_track():
    controller = FakeController()

    async def scenario():
        app = make_app(controller)
        async with app.run_test() as pilot:
            await pilot.press("slash")
            await pilot.press(*"yesterday")
            # Typing letters such as "n", "p" or "s" in the search box must not trigger shortcuts.
            assert app.query_one("#search", Input).value == "yesterday"
            await pilot.press("enter")
            await pilot.pause()
            results = list(app.query_one("#results", ListView).query(TrackItem))
            assert [item.track.name for item in results] == ["Yesterday"]
            await pilot.press("enter")
            await pilot.pause()

    run(scenario())
    assert ("search", "yesterday") in controller.calls
    assert ("play_track", "ID1") in controller.calls
    assert ("next_track",) not in controller.calls


def test_search_without_results_notifies():
    controller = FakeController(tracks=[])

    async def scenario():
        app = make_app(controller)
        async with app.run_test() as pilot:
            await pilot.press("slash", *"zzz", "enter")
            await pilot.pause()
            assert any("No songs found" in n.message for n in app._notifications)

    run(scenario())


def test_errors_are_shown_once():
    controller = FakeController(error=AppleScriptError("Music got an error"))

    async def scenario():
        app = make_app(controller)
        async with app.run_test() as pilot:
            await pilot.pause()
            await app.refresh_status()
            await app.refresh_status()
            messages = [n.message for n in app._notifications]
            assert messages.count("Music got an error") == 1

    run(scenario())
