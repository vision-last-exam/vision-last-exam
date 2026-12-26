FROM python:3.11-slim-bookworm
ARG PIP_INDEX_URL=https://pypi.org/simple
RUN pip install --no-cache-dir numpy scipy opencv-python-headless soundfile imageio-ffmpeg pillow
RUN ln -s "$(python -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())')" /usr/local/bin/ffmpeg
WORKDIR /workspace
COPY assets/ /workspace/
CMD ["sleep", "infinity"]
