FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    imagemagick libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir numpy pillow opencv-python-headless scipy

WORKDIR /workspace
COPY assets/input.jpg /workspace/input.jpg

CMD ["sleep", "infinity"]
