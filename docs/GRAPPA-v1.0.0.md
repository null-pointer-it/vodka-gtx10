## GRAPPA v1.0.0 — Pascal Edition

First standalone GRAPPA release from the VODKA GTX10 fork, based on VODKA 0.7.7.

- Pascal launcher with GPU and VRAM information, graphics controls, session statistics and log review.
- Geometry 5 worker scheduling and direct Corner binding for supported indirect draws.
- Native MeshEmu optimization for 53 Corner shaders, verified byte for byte.
- All 118 reference MeshEmu variants, including both optional compute rewrites. Experimental modes remain off.
- FSR Native, independent foliage and heat haze controls, and MVFG 2.3.
- VIrage 0.7.2 reference benchmark with separate temporary settings.

Download **GRAPPA-v1.0.0-Windows-x64.zip** and verify it against **SHA256SUMS.txt**.
Extract into a new writable directory and run **GRAPPA.exe**. Bring your own
compatible game files. Keep older installations and back up saves.

Tested primarily on GTX 1080 Ti. First-run compilation can take time.
Frame generation can introduce edge artifacts and uneven pacing. The development
benchmark used warm caches. The release includes the same specialized shaders.
See the README for test conditions, results and credits.
