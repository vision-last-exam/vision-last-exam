FROM python:3.11-slim AS media
WORKDIR /build
COPY assets/ /build/
RUN python fetch.py /recordings

FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir numpy pillow scipy opencv-python-headless
WORKDIR /workspace
COPY --from=media /recordings/ /workspace/
CMD ["sleep", "infinity"]
