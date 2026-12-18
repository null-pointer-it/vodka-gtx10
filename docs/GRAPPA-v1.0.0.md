## GRAPPA v1.0.0 — Pascal Edition

First standalone GRAPPA release from the VODKA GTX10 fork, based on VODKA 0.7.7.

- Pascal launcher with GPU and VRAM information, graphics controls, session statistics and log review.
- Geometry 5 worker scheduling, MeshEmu and ExecuteIndirect improvements.
- FSR Native, independent foliage and heat haze controls, and MVFG 2.3.
- VIrage 0.7.2 reference benchmark with separate temporary settings.

Download **GRAPPA-v1.0.0-Windows-x64.zip** and verify it against **SHA256SUMS.txt**.
Extract into a new writable directory and run **GRAPPA.exe**. Bring your own
compatible game files. Keep older installations and back up saves.

Tested primarily on GTX 1080 Ti. First-run compilation can take time.
Frame generation can introduce edge artifacts and uneven pacing. The development
benchmark used warm caches and local shader variants excluded from this archive.
See the README for test conditions, results and credits.
