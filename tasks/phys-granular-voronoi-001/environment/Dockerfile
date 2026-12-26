FROM python:3.11-slim-bookworm

ARG PIP_INDEX_URL=https://pypi.org/simple
RUN pip install --no-cache-dir numpy scipy opencv-python-headless pillow imageio-ffmpeg \
    && ln -s "$(python3 -c 'import imageio_ffmpeg as f; print(f.get_ffmpeg_exe())')" /usr/local/bin/ffmpeg

WORKDIR /workspace
COPY assets/clip_*.mp4 assets/queries.json /workspace/

CMD ["sleep", "infinity"]
