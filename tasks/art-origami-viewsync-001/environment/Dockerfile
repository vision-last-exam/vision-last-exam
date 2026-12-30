FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

RUN python -m pip install --no-cache-dir \
    numpy==2.2.6 \
    opencv-python-headless==4.12.0.88 \
    scipy==1.15.3 \
    pillow==11.3.0

WORKDIR /workspace
COPY assets/ /workspace/
CMD ["sleep", "infinity"]
