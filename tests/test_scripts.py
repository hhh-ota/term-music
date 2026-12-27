import pytest

from termmusic import scripts


@pytest.mark.parametrize("given, expected", [(-5, 0), (0, 0), (55, 55), (100, 100), (130, 100)])
def test_volume_is_clamped(given, expected):
    assert scripts.clamp_volume(given) == expected
    assert f"set sound volume to {expected}" in scripts.set_volume(given)


def test_seek_handles_negative_offsets():
    script = scripts.seek(-10)
    assert "(player position) + (-10.0)" in script
    assert "if newPosition < 0 then set newPosition to 0" in script


def test_shuffle_values():
    assert "set shuffle enabled to true" in scripts.set_shuffle(True)
    assert "set shuffle enabled to false" in scripts.set_shuffle(False)


@pytest.mark.parametrize("mode", scripts.REPEAT_MODES)
def test_repeat_modes(mode):
    assert f"set song repeat to {mode}" in scripts.set_repeat(mode)


def test_invalid_repeat_mode():
    with pytest.raises(ValueError):
        scripts.set_repeat("forever")


def test_play_playlist_quotes_name():
    assert 'play user playlist "My \\"Best\\" Songs"' in scripts.play_playlist('My "Best" Songs')


def test_play_track_uses_persistent_id():
    assert 'whose persistent ID is "ABC123"' in scripts.play_track("ABC123")


def test_search_script():
    script = scripts.search("abbey road", limit=7)
    assert 'for "abbey road" only songs' in script
    assert "if n > 7 then exit repeat" in script


def test_search_limit_must_be_positive():
    with pytest.raises(ValueError):
        scripts.search("x", limit=0)


def test_status_does_not_launch_music():
    assert scripts.STATUS.startswith('if application "Music" is not running')
