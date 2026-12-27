"""Compile every AppleScript the app can send, using macOS's ``osacompile``.

This catches AppleScript syntax errors (which Python tests cannot see) without
running the scripts or launching the Music app. It runs on the macOS CI job and
is skipped elsewhere.
"""

import shutil
import subprocess

import pytest

from termmusic import scripts

pytestmark = [
    pytest.mark.macos,
    pytest.mark.skipif(shutil.which("osacompile") is None, reason="needs macOS osacompile"),
]

SCRIPTS = {
    "status": scripts.STATUS,
    "play_pause": scripts.PLAY_PAUSE,
    "next_track": scripts.NEXT_TRACK,
    "previous_track": scripts.PREVIOUS_TRACK,
    "playlists": scripts.PLAYLISTS,
    "set_volume": scripts.set_volume(30),
    "seek": scripts.seek(-10),
    "set_shuffle": scripts.set_shuffle(True),
    "set_repeat": scripts.set_repeat("all"),
    "play_playlist": scripts.play_playlist('Tricky "quoted" \\ name'),
    "play_track": scripts.play_track("0123456789ABCDEF"),
    "search": scripts.search('the "beatles"', 10),
}


@pytest.mark.parametrize("name", sorted(SCRIPTS))
def test_script_compiles(name, tmp_path):
    result = subprocess.run(
        ["osacompile", "-o", str(tmp_path / f"{name}.scpt")],
        input=SCRIPTS[name],
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert result.returncode == 0, f"{name}: {result.stderr}"
