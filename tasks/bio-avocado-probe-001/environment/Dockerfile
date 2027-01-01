FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg libglib2.0-0 libgl1 && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir numpy scipy opencv-python-headless pillow
WORKDIR /workspace
COPY assets/ /workspace/
CMD ["sleep", "infinity"]
