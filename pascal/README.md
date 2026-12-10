# VODKA on GTX 10 (Pascal) cards

Branch `pascal-gtx10`: VODKA with the [GTX10 pack](https://github.com/cicicitroen/pascal-gtx10) (by cicicitroen,
GPL-3.0) ported onto it, for cards with neither mesh shaders nor hardware ray tracing (GTX 1080 Ti, 1080, 1070 Ti...).

**Status: ported, not yet compiled or played.** The port was done on Linux, where the `windows` crates do not build:
`larp-shader` passes `cargo check`, every changed file parses, and the rest needs a Windows build
(`.github/workflows/pascal-build.yml` does one on each push) and a run on a GTX 10 card.

## What it adds

| Piece | From the pack | Where |
|---|---|---|
| Mesh shader emulation: `d3d12.dll` in front of Windows' own, mesh draws run as compute + draw or one "corner" draw | meshemu (JamieTheAnything, GPL-3.0) | `third-party/meshemu`, `crates/larp-gpu/src/meshemu.rs`, hooks in `draw.rs` / `list.rs` |
| Rays that all miss (`LARP_RT_MISS=1`), replacement shaders that trace passed over | larp patch | `larp-shader` `emit/rayquery.rs`, `emit/sites.rs`; `shader_replace.rs` |
| Stand-in for the indirect light (interiors are black without RT), tuned live in `ambient-live.txt` | VIctory-Hydra via the pack | `crates/larp-gpu/src/ambient.rs`, `draw.rs` |
| NaN scrub (`LARP_NAN_SCRUB=1`) | AMRIATO via the pack | `emit/lower.rs` |
| Card choice (`LARP_ADAPTER`, else the card with the most VRAM) | AMRIATO via the pack | `emit/host.rs`, `host.rs` |
| Far shadow cascades without mesh objects (`LARP_SKIP_SHADOW_MESH=far`) | darner-nomesh-patch via the pack | `draw.rs` |
| Live skips (`skip=` in the live file), compact perf panel, render scales 0.45 / 0.4 | larp patch | `pipeline.rs`, `overlay/perf.rs`, `larp-game` settings |
| Phone screen readable by day | larp patch | `emit/by_hash/code.rs` |

## What differs from the pack (VODKA's code is not LarpCity's)

- **Pipeline workers**: VODKA has one pool (no menu pool), so `LARP_PRELOAD_THREADS(_MENU)` are not ported; with the patch
  loaded the pool defaults to 2 threads (`LARP_PIPELINE_WORKERS` overrides).
- **Exposure shoulder** (`planes.rs`, `evsoft=`): not ported; VODKA has no present-time exposure gain to shape.
- **The corner batch's wait** uses VODKA's buffer-scoped `barriers::clamp_after` (VODKA removed `Wait::ClampAfter`).
- **Deferred lists**: the hook that ends a corner batch goes through `with_state`, so a title list written down
  (`thin`) is resolved to VODKA's own list.
- **f16**: VODKA's native 16-bit translations are on by default; Pascal has no native 16-bit math, so the launcher sets
  `LARP_F16_NATIVE=0` and `LARP_INTERP_HIGH_HALF=0`, and the log warns if they are on for such a card.
- **SV_Barycentrics refusal and the "list did not close" dump**: VODKA has neither the refusal nor needs that
  diagnostic (the crash was fixed in meshemu); not ported. The borderless refit is already in VODKA.
- `LARP_LEAVE_OUT` (foliage) is VODKA's `LARP_SKIP_PIPELINES` in the launcher.

## Building

1. VODKA as usual: `scripts\build-release.ps1` (writes `dist\vodka-win64`).
2. The patch and the GTX 10 files into that folder: `scripts\build-meshemu.ps1` (needs VS C++ tools, Rust, Python).
3. Runtimes: `scripts\get-runtimes.ps1 -Components D3D12,FSR` in the release folder (no DLSS/Streamline/MFG on GTX).
4. Play with `Play-GTX10.cmd`.

## Testing on a GTX 10 card (what to report)

1. The log's first lines: `mesh shaders: the mesh shader patch's d3d12.dll ... is loaded`, `host device: mesh shaders
   supported=true emulated=true`, the card the device was made on, and no f16 warning.
2. The first start compiles ~60,000 pipelines (30 min to 2.5 h). A driver crash then: `LARP_PIPELINE_WORKERS=1`.
3. In game: is the world drawn (ground, buildings, people, cars)? Interiors lit? fps from F9, compared with the pack on
   LarpCity at the same spot.
4. If it crashes: `Play-GTX10.cmd dred` and the log in `logs\`.

Known from the pack: no tree leaves by default (`GTX10_FOLIAGE=1` draws them, ~20 ms a frame), glossy floors by day,
water blocks now and then, a `DEVICE_HUNG` on one GTX 1070 Ti.
