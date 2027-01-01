# Rebuild the released simulation

The seed 2351 determines the initial seven installed units, removals and replacements for two cells. The script updates the installed set before checking prerequisites, carries violations until legal refits and samples two views until every installed unit has 720 or more visible pixels in at least one. Each of 62 states contributes eight frames. The encoder receives 496 RGB frames at 8 fps without audio.

From this folder on Debian 12 x86-64 with GCC, curl and Python 3.11 in a clean virtual environment, use a new destination. The script refuses to overwrite an existing directory.

```sh
python3 -m pip install numpy==2.3.2 Pillow==11.3.0 opencv-python-headless==5.0.0.93 imageio-ffmpeg==0.6.0
export IMAGEIO_FFMPEG_EXE="$(python3 -c 'import imageio_ffmpeg as f;print(f.get_ffmpeg_exe())')"
curl -fLsS 'https://raw.githubusercontent.com/google/fonts/8409f033cd7dee08914990602f0df5f5e70e0c14/ofl/ibmplexsans/IBMPlexSans%5Bwdth,wght%5D.ttf' -o font.ttf
OPENBLAS_NUM_THREADS=1 python3 generate.py /tmp/rebuild-291 font.ttf
```

IBM Plex Sans is an external rendering dependency ([OFL](https://github.com/google/fonts/blob/8409f033cd7dee08914990602f0df5f5e70e0c14/ofl/ibmplexsans/OFL.txt)). The font and mesh checksums are checked before rendering. The generator reads neither the answer nor released images. It reads expected.json only after writing the new files. Both PNGs, the entire log.mp4 and tests/gt.json matched byte for byte. All 62 events including part counts and camera angles matched after JSON key sorting, since the order of a Python set can vary. The reference encoder is the Linux x86-64 static FFmpeg 7.0.2 binary, SHA-256 `e7e7fb30477f717e6f55f9180a70386c62677ef8a4d4d1a5d948f4098aa3eb99`. Other encoder builds or CPU features can change the MP4 hash.

## Geometry

[TheRobotStudio SO-ARM100 STEP](https://github.com/TheRobotStudio/SO-ARM100/blob/141aea7bcac2744d92998e30268c413202a56f96/STEP/SO100/Follower_Specific/SO_5DOF_ARM100_Assembly.step), Apache-2.0. See [license](../LICENSE) and [adaptation notice](../../NOTICE). The supplied modification is a tessellation of 19 solids in assembly coordinates. To avoid CAD kernel differences, the simulation starts from the exact triangles used at release. solids.xz is a single LZMA-compressed data stream of 19 pairs of NumPy arrays (vertices and zero-based triangle indices, no pickle). It contains no rendered scenes, poses, IDs per pixel or answers. draw.c rasterizes the projected triangles with a depth buffer at pixel centers. No compiler, geometry or generator is installed in the solver workspace.
