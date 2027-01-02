FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
        libgl1 \
        libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir \
        numpy \
        scipy \
        pillow \
        opencv-python-headless \
        matplotlib \
        scikit-image

WORKDIR /workspace
COPY assets/ /workspace/
