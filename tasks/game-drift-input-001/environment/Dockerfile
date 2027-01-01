FROM python:3.11-slim

RUN sed -i 's|http://deb.debian.org|https://deb.debian.org|g' /etc/apt/sources.list.d/debian.sources \
    && apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir numpy scipy pillow opencv-python-headless

WORKDIR /workspace
COPY assets/ /workspace/
CMD ["sleep", "infinity"]
