# term-music

[![Test & Coverage](https://github.com/hhh-ota/term-music/actions/workflows/test.yml/badge.svg)](https://github.com/hhh-ota/term-music/actions/workflows/test.yml)
[![Lint](https://github.com/hhh-ota/term-music/actions/workflows/lint.yml/badge.svg)](https://github.com/hhh-ota/term-music/actions/workflows/lint.yml)
[![AppleScript Check](https://github.com/hhh-ota/term-music/actions/workflows/applescript.yml/badge.svg)](https://github.com/hhh-ota/term-music/actions/workflows/applescript.yml)

Operate Apple Music from your terminal with a text user interface (TUI).

```
┌──────────────────────────────────────────────────────────┐
│ ▶ Yesterday                                              │
│ The Beatles — Help!                                      │
│ 1:02 ━━━━━━━━━━━━━━━━━━━━──────────────────────── 2:05   │
│ Volume 50%   Shuffle off   Repeat all                    │
└──────────────────────────────────────────────────────────┘
┌ Playlists ──────────┐┌ Search your library (press / ) ───┐
│ Favorites           ││ Yesterday — The Beatles  [2:05]   │
│ Chill               ││                                   │
└─────────────────────┘└───────────────────────────────────┘
 space Play/Pause  n Next  p Prev  + Vol+  - Vol-  s Shuffle  r Repeat  / Search  q Quit
```

## Requirements

- macOS with the Music app
- Python 3.10+

term-music talks to the Music app with AppleScript (`osascript`). The first time
you use it, macOS asks whether your terminal may control "Music": choose **OK**
(you can change it later in *System Settings → Privacy & Security → Automation*).

## Install

```sh
git clone https://github.com/hhh-ota/term-music.git
cd term-music
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
```

## Usage

Run `term-music` to open the TUI.

| Key | Action |
| --- | --- |
| `space` | play / pause |
| `n` / `p` | next / previous track |
| `+` / `-` | volume up / down (5%) |
| `←` / `→` | seek -10s / +10s |
| `s` | toggle shuffle |
| `r` | repeat: off → all → one |
| `/` | search songs in your library, `enter` to play |
| `enter` on a playlist | play the playlist |
| `esc` | back to the playlist list |
| `q` | quit |

There are also plain commands for scripts and shell aliases:

```sh
term-music status            # what is playing
term-music toggle            # play / pause
term-music next | prev
term-music volume [0-100]    # show or set volume
term-music playlists         # list playlists
term-music play "Chill"      # play a playlist
term-music search beatles    # search songs
```

## Development

```sh
pip install -e ".[dev]"
pytest --cov          # tests + coverage (the Music app is replaced by a fake)
ruff check . && ruff format --check .
```

### Continuous integration

| Workflow | Runner | What it does |
| --- | --- | --- |
| `test.yml` | Ubuntu, Python 3.10–3.13 | pytest with coverage (fails under 80%), coverage report in the job summary and as an artifact |
| `lint.yml` | Ubuntu | Ruff lint and format check |
| `applescript.yml` | macOS | compiles every AppleScript the app sends with `osacompile`, so AppleScript syntax errors are caught |
| `release.yml` | Ubuntu, on `v*` tags | checks the tag matches the version, builds the package, smoke-tests it and publishes a GitHub Release |

Commits that only touch documentation (`*.md`) skip the test and lint workflows.
