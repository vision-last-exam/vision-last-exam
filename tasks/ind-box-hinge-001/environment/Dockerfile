FROM python:3.12-slim
# Keep wheels out of the final image. An empty cache uses the default PyPI index.
RUN --mount=type=cache,id=vle-py312-wheels,target=/wheels,sharing=locked \
    set -eu; \
    set -- numpy==2.2.6 opencv-python-headless==4.12.0.88 scipy==1.15.3 pillow==11.3.0 imageio-ffmpeg==0.6.0; \
    if ! python -m pip install --no-compile --no-index --find-links=/wheels "$@"; then \
        python -m pip download --no-cache-dir --only-binary=:all: --dest /wheels "$@"; \
        python -m pip install --no-compile --no-index --find-links=/wheels "$@"; \
    fi; \
    ln -s "$(python -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())')" /usr/local/bin/ffmpeg
WORKDIR /workspace
COPY assets/input.mp4 /workspace/input.mp4
CMD ["sleep", "infinity"]
