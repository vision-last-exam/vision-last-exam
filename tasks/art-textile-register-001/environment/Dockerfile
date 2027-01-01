FROM python:3.11-slim
RUN set -eu; \
    packages="numpy==2.2.6 scipy==1.15.3 pillow==11.3.0 opencv-python-headless==4.12.0.88 imageio-ffmpeg==0.6.0"; \
    python -m pip install --disable-pip-version-check --no-cache-dir --only-binary=:all: --timeout 20 --retries 1 $packages || \
    python -m pip install --disable-pip-version-check --no-cache-dir --only-binary=:all: --index-url https://mirrors.aliyun.com/pypi/simple/ $packages; \
    ln -s "$(python -c 'import imageio_ffmpeg as f; print(f.get_ffmpeg_exe())')" /usr/local/bin/ffmpeg
WORKDIR /workspace
COPY assets/ /workspace/
CMD ["sleep", "infinity"]
