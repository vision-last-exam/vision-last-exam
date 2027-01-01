FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg g++ libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir numpy==2.4.6 scipy==1.17.1 opencv-python-headless==5.1.0.95 pillow==13.0.0

WORKDIR /workspace
COPY assets/ /workspace/
CMD ["sleep", "infinity"]
