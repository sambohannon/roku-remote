# roku-remote

Control a Roku TV or player from the Linux terminal, and use your own pictures as its screensaver.

- No account, no cloud, no window, nothing running unless you start it. It talks to the TV over your home network.
- It uses the internet only for YouTube searches (`roku youtube WORDS`, `roku videos WORDS`) and webhooks you add yourself.
- Made for people, scripts and AI: every action is one command, with JSON answers if you want them.
- Plain Python 3, no Python packages.
- Finds the TV by itself, also while a VPN is on.

## Install

```sh
git clone https://github.com/sambohannon/roku-remote ~/roku-remote
mkdir -p ~/.local/bin
ln -s ~/roku-remote/roku ~/roku-remote/roku-photos ~/.local/bin/
roku find
```

`~/.local/bin` must be in your `PATH`. Needs `ip` (iproute2). For pictures: `ffmpeg` and `curl`, plus `feh` for the preview.
For the pop-up menu: `rofi`, and `notify-send` for its messages.

On the TV, set **Settings > System > Advanced system settings > Control by mobile apps** to **Enabled**.
Otherwise the TV may refuse button presses. This also lets other devices on your network control the TV.

## Remote

```sh
roku                    # live remote: arrows, Enter, space, + and -, q to quit
roku menu               # pop-up menu (rofi)
roku home               # press a button
roku volup*5            # press it five times
roku open youtube       # open an app by part of its name
roku youtube lofi music # play the first YouTube match, or give a link
roku videos lofi music  # list matches and pick one
roku volume 15          # exactly 15, checked on the TV
roku sleep 30           # TV off in 30 minutes; roku sleep off cancels
roku type blade runner  # type into the box on the screen
roku status
roku movie              # a mode: several steps in one
```

Modes live in `~/.config/roku/modes`:

```
movie = on, wait 3, open Jellyfin
night = volume 8, sleep 30
```

More than one Roku? Choose with `roku find IP`, or put the TV's hardware address in `~/.config/roku/mac`.

The sleep timer uses systemd, and only works while the computer is on and awake.
Some TVs cannot report their volume. `roku volume 15 --from-zero` goes all the way down first, then up to 15.

## For AI and scripts

```sh
roku --json actions     # everything it can do: actions, buttons, your modes, the TV's apps
roku --json status      # power, app, playback, volume (null when the TV does not say)
roku --json videos lofi music
```

Any action works with `--json` first. Mistakes give `{"ok": false, "error": "..."}` and exit code 1.
To tell an AI about it: *"Control the TV with the `roku` command. Run `roku --json actions` to see what it can do."*

Then ask in plain words: *"Put on some lofi, volume 15, and turn the TV off in an hour."*

### Planned: your own TV channel, run by AI

Not built yet. The idea:

> "Give me a 90s Saturday morning: cartoons, old commercials, some music videos, and turn it off at noon."

The AI picks the videos, and `roku channel` plays them one after another, like a real channel.
Ask for "less talking, more music" halfway through and the lineup changes. Saved channels would play again without any AI.

## Webhooks

**Out:** `roku watch` prints a line of JSON when the power, app, playback or volume changes, and sends it to each address in
`~/.config/roku/webhooks` (one per line), or to the ones you name: `roku watch https://example.com/hook`.
Each message includes the name of the app on the screen, so only use addresses you trust.

**In:** `roku serve` lets other programs send actions, as a JSON list:

```sh
curl -H "Authorization: Bearer $(cat ~/.config/roku/token)" -d '["volume", "15"]' http://127.0.0.1:8765
```

Only this computer can reach it, unless you start it with `--lan`. The token is made the first time and is always needed.
With `--lan` it is sent unencrypted, so use that only on a network you trust. Both run until you press Ctrl+C.

## Your pictures as the screensaver

```sh
roku photos setup              # one time, explains how to turn on developer mode
roku photos add ~/Pictures/*.jpg
roku photos preview
roku photos send
```

Then on the TV: **Settings > Theme > Screensavers > My Photos**.

- Up to 30 jpg, png or webp pictures, resized to fit Roku's limit of about 4 MB. No HEIC.
- Location and camera details are removed. The pictures are stored on the TV, so the computer can be off.
- `roku photos set seconds 30` and `roku photos set clock 12|24|off` change the settings; send again after.
- Roku has room for one homemade app at a time. Yours is not replaced unless you say `--replace`.
- The developer password is saved in `~/.config/roku/dev-password`, readable only by you.

## Tests

```sh
python3 tests/remote.py
python3 tests/more.py
python3 tests/photos.py
```

They use a pretend Roku, so nothing happens on your TV.

**Status:** new. On a Hisense Roku TV with Roku OS 16, these work: finding the TV, button presses, listing apps,
and reading the volume and playback. Setting an exact volume, YouTube, webhooks and the screensaver are so far
tested only against the pretend Roku.

Not affiliated with Roku. MIT licence.
