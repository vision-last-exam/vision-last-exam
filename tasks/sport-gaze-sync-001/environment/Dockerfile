FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg libglib2.0-0 libgl1 && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir numpy scipy opencv-python-headless pillow
WORKDIR /workspace
COPY assets/eyes.mp4 /workspace/eyes.mp4
COPY assets/reference.mp4 /workspace/reference.mp4
CMD ["sleep", "infinity"]
