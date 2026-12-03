# Command line arguments

The Digicart player (`music.py` or the PyInstaller-built exe) accepts optional flags for audio routing and TCP listen ports. All other settings (host IP, music folder, file types, and so on) still come from `player.config`.

Run with no arguments to start the player using `player.config` defaults.

```text
python music.py
kgo_digi_player_v13.exe
```

Built-in help:

```text
python music.py --help
```

---

## `--list-audio-devices`

Prints a table of audio output devices VLC can use, then exits. Does not start TCP listeners or scan the music library.

| Column        | Meaning |
|---------------|---------|
| **IDX**       | Row index (for reference only; playback uses **DEVICE_ID**) |
| **DESCRIPTION** | Friendly name (e.g. Dante Virtual Soundcard endpoints on Windows) |
| **DEVICE_ID** | Opaque string to pass to `--audio-device` |

```text
python music.py --list-audio-devices
python music.py --list-audio-devices --audio-aout wasapi
```

If the list is empty, install VLC on the machine and try `--audio-aout wasapi` (Windows) or another module name VLC supports on your platform.

---

## `--audio-device` `DEVICE_ID`

Routes all playback to the given LibVLC device identifier. Use the exact **DEVICE_ID** string from `--list-audio-devices`, not the description column.

On Windows, device IDs often contain `{` and `}`; wrap the value in quotes in cmd or PowerShell:

```text
python music.py --audio-device "{0.0.0.00000000}.{xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx}" --audio-aout wasapi
```

If this flag is omitted, VLC uses its default output (typically the Windows default playback device).

---

## `--audio-aout` `MODULE`

Selects the VLC audio output module used to create the LibVLC instance and to enumerate devices. Use the same value for listing and for normal playback so **DEVICE_ID** values stay consistent.

Common values on Windows:

| Module        | Notes |
|---------------|--------|
| `wasapi`      | Recommended starting point on modern Windows |
| `mmdevice`    | Alternative Windows device backend |
| `directsound` | Older Windows backend |

Example:

```text
python music.py --audio-aout wasapi --list-audio-devices
python music.py --audio-aout wasapi --audio-device "{device-id}" --ports 8001
```

If omitted, the player uses VLC’s default audio output module; device listing may also try common Windows modules when the first enumeration returns no devices.

---

## `--ports` `PORTS`

Comma-separated TCP ports to listen on for Digicart commands. Overrides the `PORTS` setting in `player.config` for this process only.

```text
python music.py --ports 8001
python music.py --ports 8001,8002
```

Invalid entries in the list are skipped with a message; valid integers are used.

**Note:** A single process with multiple ports still drives **one** shared VLC player. For independent playout to different physical or Dante channels on one PC, run **separate processes**, each with its own `--ports` and `--audio-device`.

---

## `--play-cut` `CUT`

Starts playback immediately after the music library is scanned, without waiting for a TCP Digicart command.

**CUT** is the cut id taken from the start of a file or playlist folder name (the part before the first space), using drive_directory_cut format with underscores, for example `1_0_0` for a folder named `1_0_0 - 3pm Playlist`.

| Cut type | Startup behavior |
|----------|------------------|
| **Playlist folder** | Plays the current track in the folder, then advances through the playlist in order and wraps to the first track when the list ends (same as repeated Digicart play commands on that cut). |
| **Single file** | Plays that file once; does not auto-advance to other cuts. |

If the cut id is missing from the music folder, the program prints available cuts and exits.

```text
python music.py --play-cut 1_0_0
python music.py --play-cut 1_0_0 --audio-device "{device-id}" --audio-aout wasapi --ports 8001
```

Use this for unattended background music: launch at login or from a service with the playlist cut id and optional audio device flags.

---

## Typical workflows

### Pick an output device once

1. List devices (with `--audio-aout` if needed).
2. Copy the **DEVICE_ID** for the desired channel.
3. Start the player with `--audio-device` and the same `--audio-aout` you used when listing.

### Two Dante (or other) outputs on one PC

Run two instances from the same folder (shared `music/` and `player.config`), with different ports and devices:

```text
kgo_digi_player_v13.exe --ports 8001 --audio-device "{id-channel-1}" --audio-aout wasapi
kgo_digi_player_v13.exe --ports 8002 --audio-device "{id-channel-2}" --audio-aout wasapi
```

Point each Digicart (or automation) at the matching IP and port.

### Background playlist on startup

Use a playlist folder cut and `--play-cut` so the player begins looping as soon as it starts:

```text
kgo_digi_player_v13.exe --play-cut 1_0_0 --audio-device "{device-id}" --audio-aout wasapi
```

Digicart TCP control remains available for stop, pause, or other cuts while the playlist runs.

---

## Prerequisites

- **VLC** must be installed on the playout PC; `python-vlc` binds to the system LibVLC installation.
- Python dependencies: see `requirements.txt`.
