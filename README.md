# Iris

The plugin of Iris, a round touch screen, in the person's ECH0. The device draws what this plugin says and tells it what
was touched; everything else happens here.

## What it does for the person

- Shows their whole ECH0 on the device: Home, the chat with their AI, artifacts, the Marketplace, notices, memory,
  computers and settings, in Spanish or English, light or dark.
- Shows the **faces** other plugins give it, with any design, and what the AI puts on the glass at the moment.
- Gives ECH0's settings a page, Iris: the glass live (a finger or the keyboard there touches the device), its light, its
  sound, its language, where it starts and its program.

What installs, deletes or gives a permission counts only from the person's own finger on the glass, never from the AI's.

## What it offers

| | |
|---|---|
| `nix.iris@1` | what the device talks to (`view.get`, `view.act`, `view.sure`, `image.get`, `glass.put`) and what the page asks (`devices.list`, `device.set`, `device.do`, `device.watch`, `device.forget`, `glass.get`); in `connector.json` |
| `nix.faces@1` | the contract of a face: `describe`, `get`, `act`. Any plugin may provide it; this one gives the simple home |
| Tools of the AI | `iris__guide` (how to make a face), `iris__check`, `iris__look`, `iris__show`, `iris__control` |
| It listens to | `FaceChanged`, which a face publishes when it has something new, and the changes of the parts of ECH0 it shows |
| Screen | `ui/screen.js`, in Settings |

Every other contract it reads is optional: a part that is missing, or answers badly, has a page that says so.

## What it keeps

`devices.json` in its data folder: the name, the settings and the last state of each device (at most 16). Pictures and
views stay in memory. The device keeps its session and the wifi's password: only the wifi's name and signal come here.

## Code

| | |
|---|---|
| `backend/__init__.py` | puts the parts together |
| `backend/domain/` | what a view may be (`view`, `pieces`, `canvas`, `cleaner`), Iris's own design (`kit`, `paint`, `letters`), settings, sounds, PNG; no clock and no disk |
| `backend/ports/` | what the features ask of the outside |
| `backend/adapters/` | the devices and their file, the other plugins, and the files that ship: `guide.txt`, `firmware.json` (the newest program of the device) |
| `backend/features/glass/` | what the device talks to |
| `backend/features/screens/` | ECH0's own pages on the glass, one module per part |
| `backend/features/panel/`, `ai_tools/` | the page in Settings, and the AI's tools |

`domain/icon_shapes.py` and `domain/letter_widths.py` are written by the tools that come with the device's program.

## Tests

They need Python 3.10+, pytest, ECH0's runtime with its test kit (`sdk/python` of the ECH0 repository) and, for the
page, Node:

```bash
uv run python scripts/test_plugins.py --root PATH_OF_THIS_FOLDER   # from the ECH0 repository
python -m pytest                                                   # from here, with the ECH0 repository beside it (../ech0)
```

## The two copies

This folder is its own repository, `ech0-plugin-iris`, from which it is published. The ECH0 repository holds the same
files in `devices/iris/plugins/iris`, beside the device's program: `scripts/mirror_published_plugin.py` there brings
that copy in step. They are never different on purpose.
