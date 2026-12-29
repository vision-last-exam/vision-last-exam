FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
        ffmpeg \
        libgl1 \
        libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
        numpy==2.1.3 \
        opencv-python-headless==4.10.0.84 \
        pillow==11.0.0 \
        scipy==1.14.1

WORKDIR /workspace
COPY assets/ /workspace/
