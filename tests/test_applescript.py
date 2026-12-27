import subprocess
from types import SimpleNamespace

import pytest

from termmusic import applescript
from termmusic.applescript import AppleScriptError, quote, run_osascript


def test_quote_plain_text():
    assert quote("Chill Mix") == '"Chill Mix"'


def test_quote_escapes_quotes_backslashes_and_newlines():
    assert quote('a "b" \\ c\nd') == '"a \\"b\\" \\\\ c\\nd"'


def test_quote_prevents_script_injection():
    evil = 'x" & (do shell script "rm -rf ~") & "'
    quoted = quote(evil)
    # Every double quote inside is escaped, so the string literal is never closed early.
    assert quoted.count('"') - quoted.count('\\"') == 2


@pytest.fixture
def has_osascript(monkeypatch):
    monkeypatch.setattr(applescript.shutil, "which", lambda name: "/usr/bin/osascript")


def test_run_osascript_returns_stdout(monkeypatch, has_osascript):
    calls = {}

    def fake_run(cmd, **kwargs):
        calls["cmd"] = cmd
        calls["input"] = kwargs["input"]
        return SimpleNamespace(returncode=0, stdout="hello\n", stderr="")

    monkeypatch.setattr(applescript.subprocess, "run", fake_run)
    assert run_osascript('return "hello"') == "hello"
    assert calls["cmd"] == ["osascript", "-"]
    assert calls["input"] == 'return "hello"'


def test_run_osascript_raises_on_failure(monkeypatch, has_osascript):
    monkeypatch.setattr(
        applescript.subprocess,
        "run",
        lambda cmd, **kw: SimpleNamespace(
            returncode=1, stdout="", stderr="execution error (-1728)"
        ),
    )
    with pytest.raises(AppleScriptError, match="-1728"):
        run_osascript("bad")


def test_run_osascript_failure_without_stderr(monkeypatch, has_osascript):
    monkeypatch.setattr(
        applescript.subprocess,
        "run",
        lambda cmd, **kw: SimpleNamespace(returncode=2, stdout="", stderr=""),
    )
    with pytest.raises(AppleScriptError, match="status 2"):
        run_osascript("bad")


def test_run_osascript_timeout(monkeypatch, has_osascript):
    def fake_run(cmd, **kwargs):
        raise subprocess.TimeoutExpired(cmd, kwargs["timeout"])

    monkeypatch.setattr(applescript.subprocess, "run", fake_run)
    with pytest.raises(AppleScriptError, match="timed out"):
        run_osascript("delay 100", timeout=1)


def test_run_osascript_requires_macos(monkeypatch):
    monkeypatch.setattr(applescript.shutil, "which", lambda name: None)
    with pytest.raises(AppleScriptError, match="needs macOS"):
        run_osascript("return 1")
