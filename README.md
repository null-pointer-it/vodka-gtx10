# GRAPPA 1.0 · Pascal Edition

**A Windows x64 compatibility layer for GeForce GTX 10 series cards**
Maintained by [nullpointerit](https://github.com/null-pointer-it) ·
[Download v1.0.0](https://github.com/null-pointer-it/GRAPPA/releases/tag/v1.0.0) ·
[Report a problem](https://github.com/null-pointer-it/GRAPPA/issues)

[![Support GRAPPA on Ko-fi](https://img.shields.io/badge/Support_GRAPPA_on_Ko--fi-FF5E5B?style=for-the-badge&logo=kofi&logoColor=white)](https://ko-fi.com/nullpointerit)

GRAPPA continues the VODKA GTX10 fork with a standalone launcher and a rendering
path tuned for NVIDIA Pascal. The first release focuses on the cost of translating
mesh shaders, recording draw commands and presenting generated frames.
The primary test card is a GTX 1080 Ti with 11 GB. Other GTX 10 models still need testing.

[Setup](#setup) · [Rendering changes](#rendering-changes) ·
[Benchmark](#benchmark) · [Troubleshooting](#troubleshooting) · [Source](#source)

## Setup

1. Use Windows x64 with a recent NVIDIA driver and Microsoft Edge WebView2.
   Supply your own compatible Xbox Series game files. The reference test used
   build 1.0.2.1.
2. Download **GRAPPA-v1.0.0-Windows-x64.zip** and **SHA256SUMS.txt**.
   Compare the SHA-256 with the output of the command below.
3. Extract the **whole ZIP** to a new writable directory outside the game and
   any previous VODKA installation. Run **GRAPPA.exe**.
4. Select the game folder containing `game_scarlett_master.exe`. Choose
   **Series S** and launch once with frame generation off. Allow the initial
   shader conversion and pipeline preparation to finish.

```powershell
Get-FileHash .\GRAPPA-v1.0.0-Windows-x64.zip -Algorithm SHA256
```

**Keep your saves safe.** GRAPPA stores title settings and saves under
`state/data`, caches under `state/cache-077` and launcher preferences beside
the executable. Back up your saves before upgrading. Extract updates into a
fresh directory because the archive includes initial graphics settings.

## Rendering changes

### MeshEmu and Corner vertex shaders

Pascal needs a different path for workloads written for hardware mesh shaders.
For eligible mesh and pixel shader pairs, MeshEmu builds a Corner vertex shader
that emits triangle corners in a draw call. This avoids a separate compute pass
and the synchronization needed to consume its output.

The Geometry 2 optimizer now runs inside **meshemu-conv.exe**. It recognizes
53 profiled Corner shader IDs. For these shaders it removes redundant index
selections, traces which calculations feed visible outputs, and drops unused
arithmetic. It also shares matching calculations between the primitive and
vertex stages where the first value is available to both. On 44 of the 53
reference inputs it can reject an unused triangle as soon as the primitive
count is known.

MeshEmu checks the resulting DXIL identifier against the reference before
writing a generated variant. It keeps the original Corner shader available if
the optimized pipeline cannot be created. The converter needs no Python
installation. All 53 regenerated files matched their reference SHA-256 hashes
in the development test.

### Geometry 5 and ExecuteIndirect

The CPU translates command lists on multiple workers. Geometry 5 removes
finished lists from the pending batch, prioritizes work by size and lets the
submitting thread take queued work while other workers finish. Completed lists
are submitted in their original order.

For supported indirect draws the proxy binds the Corner pipeline directly.
Per-thread lookup caches reduce repeated searches for pipeline state.
The compact cache keeps compiled shader output and skips optional text dumps.

### Frame generation and image quality

MVFG 2.3 provides 2×, 3× and 4× presentation modes. Its lower-edge correction
uses screen position to stabilize the border during motion. A luminance check
limits bright or dark outliers when the two rendered frames agree. Test fast
turns, vehicle silhouettes and dark areas for remaining artifacts.

The launcher exposes FSR Native, Reflex, Heat Haze and separate Tree Leaves
quality controls. Restart after changing leaf quality. Ultra uses the original
leaf shaders. A 1920×1080 output can use 1920×1072 internally due to alignment.

### Included shader variants

| MeshEmu folder | Files | Role in the standard launcher |
| --- | ---: | --- |
| geometry2 | 53 | Active for matching Corner shaders |
| grappa | 2 | Optional compute rewrites, disabled |
| geometry | 53 | Earlier Corner implementation, inactive |
| geometry3 | 7 | Experimental vertex reuse, disabled |
| compute2 | 3 | Experimental integer reuse, disabled |

These 118 specialized DXIL files are separate from the 105 compiled shaders
under `shader-replace`. The two optional compute rewrites simplify index
arithmetic and reuse lane calculations. The launcher leaves their experimental
switches off, as on the reference installation. No game executable, saves,
pipeline cache or benchmark recordings are included.

## Benchmark

**23.60 rendered FPS overall** on the development GTX 1080 Ti. This is a
reference measurement from before the release packaging changes. The final
ZIP still needs a fresh-install gameplay run.

| VIrage reference segment | Mean FPS | 95th percentile frame time |
| --- | ---: | ---: |
| Abismo Key Road | 27.74 | 40.96 ms |
| Vice City Downtown | 22.76 | 52.21 ms |
| Atlantic Coast | 23.32 | 50.91 ms |
| Port Gellhorn Road | 23.74 | 47.98 ms |
| Jason’s House | 22.53 | 53.57 ms |
| Fast Drive | 22.78 | 58.54 ms |

VIrage 0.7.2 recorded 10,602 presentation intervals. Median frame time was
42.05 ms, p95 was 53.63 ms and p99 was 62.35 ms. The overall rate uses the
entire measured duration. The six segments have different lengths.

**To repeat the test**, use Series S, 1920×1080, FSR Native, sharpening off,
Reflex Boost and frame generation off. Disable motion blur and both vignettes.
The reference used NVIDIA driver 582.78 and warm caches. Run **Home → Benchmark**
with the game focused for about 11 minutes. Avoid background workloads and
leave the controls alone. Open **Results** and check for a complete run.

With frame generation enabled, presentation rates can include interpolated
frames. Report the multiplier when sharing results. CPU, driver, temperatures
and cache state can affect measurements even on the same GPU.

## Troubleshooting

- **Slow first launch** — Let shader preparation finish. New areas may trigger
  more conversions. Check the latest session in **Logs**.
- **Unexpected frame times** — Check for background applications, a cold cache
  or a contaminated benchmark. Results are stored under `VIrage/runs`.
- **Rendering issue** — Include the GPU, driver, resolution, settings and a
  short reproduction in a GitHub issue. Remove personal paths from logs.

## Source

GRAPPA is an independent fork of [VODKA by skuza](https://github.com/skuza-oss/vodka)
based on 0.7.7 and the LARP project. See the [build prerequisites and contributor credits](docs/VODKA-README.md),
[MeshEmu sources](third-party/meshemu), [VIrage 0.7.2 sources](https://github.com/VIrage-bench/VIrage/tree/18d6a998f0f63286424ff59c19e451301256f6d9)
and [GPLv3 license](LICENSE). Third-party notices accompany the individual runtimes.

From the repository root, install the launcher dependencies and Python with
Pillow. With the locked Rust dependencies cached, run the following in PowerShell.

```powershell
Push-Location third-party/meshemu/conv
cargo test --locked --offline
cargo build --release --locked --offline
Pop-Location
python pascal/build_grappa_launcher.py
node --experimental-strip-types --test pascal/grappa_native.test.mjs
```

The packaging tool takes a prepared reference runtime as input. It checks
the core, settings, shader variants, FidelityFX DLLs and VIrage manifest
before writing the ZIP and SHA-256 file under `target/release-grappa`.
