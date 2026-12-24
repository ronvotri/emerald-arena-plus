# Nintendo 3DS versions

Built on [Emerald 3DS](https://github.com/ZallaxDev/emerald-3ds) 0.6.1 by Zallax and
contributors. This folder is CC BY-NC-SA 4.0, like the project it changes.

| Page | Game | Languages | SD folder |
|---|---|---|---|
| `3ds/` | Emerald 3DS, turn-based | Vietnamese, English | `/3ds/emerald3ds-vn` |
| `3ds-arena/` | Emerald Arena Plus, real time | Vietnamese, English | `/3ds/emerald3ds-vn-arena` |

The languages of one game share its folder and save. Neither touches `/3ds/emerald3ds`.

1. `TARGET=release build_3ds.sh` (`GAME_LANG=en`, `ARENA=`, `ARENA_ART=`): the program, without game data.
2. `release_3ds.sh`: the recipe that rebuilds the game data from a player's ROM.
3. `package_3ds.py`: the files the web page downloads, attached to a `3ds-...` release.

Never publish `emerald3ds.3dsx` (the development build) or a `.pak`: both hold game data.
