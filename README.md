# GRAPPA 1.0

**Windows x64 · NVIDIA GeForce GTX 10 series · by nullpointerit**

GRAPPA is the successor to VODKA GTX10. It combines a Pascal-focused launcher,
MeshEmu and the VODKA 0.7.7 core with Geometry 5 scheduling and MVFG 2.3.
This independent fork is maintained by null-pointer-it.

[Download](https://github.com/null-pointer-it/GRAPPA/releases/tag/v1.0.0) ·
[Report an issue](https://github.com/null-pointer-it/GRAPPA/issues) ·
[Support development](https://ko-fi.com/nullpointerit)

## First launch

1. Use Windows x64, an up-to-date NVIDIA driver and Microsoft Edge WebView2.
   The primary test card is a GTX 1080 Ti with 11 GB. Other Pascal cards remain unverified.
2. Extract the entire Windows ZIP into a new writable folder. Keep your VODKA
   installation intact. Avoid extracting into a game folder or Program Files.
3. Run **GRAPPA.exe** and select the folder containing your own compatible
   Xbox Series game files (game_scarlett_master.exe). No game files are supplied.
4. Choose Series S and start with Frame Generation off. The first launch can take
   longer while shaders and pipelines are prepared. Check Logs if startup fails.
5. For updates, download a fresh ZIP. Back up state/data before migrating.
   The default save and cache folders are state/data and state/cache-077.
   The launcher stores its configuration beside GRAPPA.exe.

## Graphics and benchmarking

FSR Native targets the output resolution with internal alignment. At 1080p the
render size can be 1920×1072. Tree Leaves and Heat Haze are separate controls.
Restart after changing leaf quality. MVFG offers 2×, 3× and 4×. Check for
edge artifacts, flicker and uneven pacing during turns.

**Home → Benchmark** runs the VIrage 0.7.2 reference route in about 11 minutes.
Run the game once first. Keep it focused, leave the controls alone and avoid
background workloads. Results are saved under VIrage/runs. Compare complete
runs using the same settings. With frame generation enabled, presentation FPS
can include interpolated frames.

## Development benchmark

GTX 1080 Ti, Series S, 1080p FSR Native, Reflex Boost, frame generation off.
VIrage recorded 10,602 intervals at **23.60 FPS** overall, with a median of
42.05 ms and a 95th percentile of 53.63 ms.

| Reference segment | FPS |
| --- | ---: |
| Abismo Key Road | 27.74 |
| Vice City Downtown | 22.76 |
| Atlantic Coast | 23.32 |
| Port Gellhorn Road | 23.74 |
| Jason’s House | 22.53 |
| Fast Drive | 22.78 |

The development machine used local shader variants and warm caches. The public
archive excludes these files. MeshEmu falls back to local conversion and the
standard corner shader. Performance on a fresh install may differ.

## Source and credits

GRAPPA is based on [VODKA by skuza](https://github.com/skuza-oss/vodka)
and LARP. See [upstream credits and build prerequisites](docs/VODKA-README.md),
[MeshEmu](third-party/meshemu), [VIrage 0.7.2 source](https://github.com/VIrage-bench/VIrage/tree/18d6a998f0f63286424ff59c19e451301256f6d9)
and the [GPLv3 license](LICENSE). Third-party notices accompany each runtime.
Report GRAPPA issues in this fork. Remove personal paths before sharing logs.

For the Windows launcher, install the upstream launcher dependencies and Python
with Pillow. With the locked Rust dependencies available locally, run
`python pascal/build_grappa_launcher.py` from the repository root.
Run `node --experimental-strip-types --test pascal/grappa_native.test.mjs`
after generation. The launcher is written to target/GRAPPA.exe.
The packaging script takes a tested runtime directory as its argument and
checks the 1.0 core hash, AMD files and VIrage manifest before writing the ZIP.
