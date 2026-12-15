# VODKA for GTX 10 (Pascal) cards

**Unofficial fork.** [VODKA](https://github.com/skuza-oss/vodka) by **skuza**, with the
[GTX10 pack](https://github.com/cicicitroen/pascal-gtx10) by **cicicitroen** ported onto it, so it runs on cards
that have neither mesh shaders nor hardware ray tracing: GTX 1080 Ti, 1080, 1070 Ti, 1070, 1060...

Not supported by skuza or by the GTX10 pack's author: report problems in this repository's Issues, not in their
communities.

**You need your own copy of the game.** This repository and its releases contain no game files, game code, game
assets or saves.

## How it runs (GTX 1080 Ti, Ryzen with 12 threads, 1080p output)

VODKA 0.7.5 GTX 10 build, 1440p output, foliage off: **+37 % fps** with FSR balanced and **+30 %** with ultra
quality over 0.7.3-gtx10.1 (the command-list cache back at its size before 0.7.2).

Measured from the logs, in the world, frame generation off unless noted:

| Render size (F10 > Picture > Upscaler mode) | VODKA GTX 10 | LarpCity + GTX10 pack |
|---|---|---|
| 768x432 (0.4) | ~28 fps (the title's 30 fps cap) | - |
| 1120x624 (balanced) | **~23.5 fps**, slowest 5 % of frames 64-66 ms | 13.6-17.8 fps, 91-130 ms |
| 1280x720 (quality) | ~22 fps | - |
| 1472x832 (ultra quality) | ~20 fps | - |

VODKA 0.5.5 GTX 10 build, quality (1280x720): ~22 fps, ~20 in the busiest parts of the city.
VODKA 0.6.0 GTX 10 build, balanced with MVFG 3x, 26 min in the city: 23.4 fps real frames (0.5.5: 22.8), slowest 5 % 19.8.

With FSR frame generation 2x the screen shows about twice those numbers (input still follows the real frame rate).
With MVFG 3x at balanced: ~24 fps real frames (median 23, slowest 5 % ~20), the same as without it, and the screen
shows up to three times that. Tree leaves on cost ~1.5 fps (22.0 instead of 23.5 at balanced).
Not the exact same spots in both, but consistent across runs: roughly 30-70 % more fps than LarpCity + the pack at the
same resolution, and much steadier frame times.

## Setup

1. Download the zip from **Releases** and extract it to a new folder, e.g. `E:\VODKA-GTX10` (an SSD is better).
   `vodka.exe`, `d3d12.dll` and the `meshemu` folder must be directly in it.
2. Open PowerShell in that folder and run:
   ```powershell
   Get-ChildItem -Recurse | Unblock-File
   powershell -ExecutionPolicy Bypass -Command "& .\scripts\get-runtimes.ps1 -Components D3D12,FSR"
   ```
   (DirectX 12 Agility runtime and AMD FSR; no DLSS or Streamline on GTX cards.)
3. Once, as administrator (right-click PowerShell > Run as administrator), in that folder: `.\vodka.exe nvprofile`
   (sets the NVIDIA driver profile VODKA needs).
4. Back up your saves (`%LOCALAPPDATA%\larp\data`).
5. Start the game the normal VODKA way: the VODKA launcher (pick your game folder there, then Play), or
   `vodka.exe run`. `vodka.exe` sees the GTX 10 card and applies the GTX 10 settings by itself (the log says
   `GTX 10 profile: on`). `Play-GTX10.cmd` still works too. If you played with it before, the launcher picks up its shader cache and saves
   by itself (nothing is compiled again).
   The first start compiles 60,000-90,000 pipelines for your card: from 30 minutes to a few hours, once (again after
   a driver update). Leave it running.
6. In game, **F10 > Picture**: Upscaler **FSR**, Upscaler mode **balanced** or **quality**, Frame generator **FSR**,
   Frame generation **2x**. **F9** shows the fps.

Saves from LarpCity: copy `data\7952987A\saves` of your LarpCity folder to `%LOCALAPPDATA%\larp\data\7952987A\saves`
with the game closed (rename the existing folder first, as a backup).

## What it changes from VODKA

- **Mesh shader emulation** ([meshemu](third-party/meshemu) by JamieTheAnything, with the GTX10 pack's fixes): a
  `d3d12.dll` beside `vodka.exe` runs the title's mesh draws as compute + draws.
- **Rays that all miss** (`LARP_RT_MISS=1`): no hardware ray tracing needed; replacement shaders that trace are passed
  over.
- **A stand-in for the indirect light** (from VIctory-Hydra via the pack), tuned live in `ambient-live.txt`
  (keys in `REGLAGES.md`, in French): without it interiors are black.
- NaN scrub and card choice (from AMRIATO), far shadow cascades without mesh objects (from darner-nomesh-patch),
  render scales 0.45 and 0.4, the 32-bit shader math Pascal needs (VODKA's 16-bit translations off).
- **Stand-ins under promoted bindings** (VODKA 0.7.2+): the indirect light and the reflections find their textures
  again; water reflects the light around it instead of a white sky.
- **The GTX 10 profile, built into `vodka.exe`**: on a card without mesh shaders (GTX 10, GTX 9, TITAN X/Xp/V,
  Quadro P/M) it turns off what the card can't do (ray tracing, 16-bit shader math, DLSS and Streamline) even when the
  launcher asks for it, and sets the pack's defaults where nothing else did (6 compile threads, the skipped and
  foliage pipelines, the indirect light stand-in, the compact overlay). Before the game starts it also converts the
  mesh pairs seen in earlier runs to the fast "corner" path. `LARP_GTX10_PROFILE=0` turns it off, `=1` forces it.
- **F10 → Tree leaves and heat haze** (off by default, takes effect at the next start): the 34 heaviest programs on these cards. About
  20 ms a frame on a GTX 1080, but only ~1.5 fps on a GTX 1080 Ti at balanced, so on faster cards it is worth turning on.
- **MVFG frame generation** (ported from PascalVODKA): F10 → Frame generator `mvfg`, Frame generation 2x/3x/4x.
  Any card, from the game's motion vectors; a fast camera turn shows the real frame (`LARP_FG_TURN_RESET`, degrees).
  The HUD is generated with the picture, so it can smear a little on generated frames.

Details of the port: what came from the pack and what was adapted to VODKA's code are listed in the commits of the
`pascal-gtx10` branch.

## Known issues

- **Every VODKA update recompiles most shaders** on GTX 10 cards (the translator changes, and NVIDIA's compiler for
  Pascal is slow): expect from tens of minutes to a few hours at the first start of a new release. More threads
  help at that menu: `set "LARP_PIPELINE_WORKERS=8"` in `config-gtx10.cmd` with 32 GB of RAM and 12+ threads.
- **VODKA's warm manifest is off** (`LARP_WARM_MANIFEST=0` in the GTX 10 profile): with it, the mesh shader patch gets
  empty mesh pipelines and models are black or missing. It only shortens the start (by about 10 s here).
- If textures look missing right after loading a save, give them a few seconds to stream in.
- Tree and palm leaves are off by default: launcher Settings → World detail (applies at the next start).
- Car paint can still flicker in the city; indoor daylight can be wrong (reflections without ray tracing).
- Water shows blocks now and then.
- 5 compute shaders do not translate and are skipped; no visible effect noticed so far.
- Tested on one GTX 1080 Ti only. Other GTX 10 cards (6-8 GB) may need the 0.4 or 0.45 render scale.

If it crashes: turn on **GPU crash details** in the launcher (Settings > Advanced; or `Play-GTX10.cmd dred`), play
until it crashes again, then attach the log to an Issue.

## Building

Push to the `pascal-gtx10` branch: `.github/workflows/pascal-build.yml` builds `vodka.exe` and the patch on Windows.
A tag `v*-gtx10*` also publishes a pre-release (skuza's VODKA release zip with this build put in). By hand:
`scripts\build-release.ps1`, then `scripts\build-meshemu.ps1` (Visual Studio C++ tools, Rust, Python 3).

## Credits and licence

VODKA by skuza; larp by its authors; the GTX10 pack by cicicitroen; meshemu by JamieTheAnything; fixes carried by the
pack from VIctory-Hydra, AMRIATO and darner-nomesh-patch; MVFG by Omnicrash (LarpCity), ported to VODKA by
Ausbloke in [PascalVODKA](https://github.com/CheatoOfficial/pascalvodka). All GPL-3.0-or-later; this fork too (see `LICENSE`).
