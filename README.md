# roku-remote

Control a Roku TV or player from the Linux terminal, and use your own pictures as its screensaver.

- No account, no cloud, nothing running in the background. It talks to the TV over your home network.
- The one exception: `roku youtube WORDS` looks the words up on youtube.com from your computer.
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
roku type blade runner  # type into the box on the screen
roku status
roku movie              # a mode: several steps in one
```

Modes live in `~/.config/roku/modes`:

```
movie = on, wait 3, open Jellyfin
night = voldown*5
```

More than one Roku? Choose with `roku find IP`, or put the TV's hardware address in `~/.config/roku/mac`.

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
python3 tests/photos.py
```

They use a pretend Roku, so nothing happens on your TV.

**Status:** new. Finding a TV and reading its status work on a Hisense Roku TV with Roku OS 16.
Button presses and the screensaver are so far tested only against the pretend Roku.

Not affiliated with Roku. MIT licence.
