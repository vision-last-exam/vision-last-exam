FROM python:3.11-slim

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
    numpy==1.26.4 \
    scipy==1.13.1 \
    opencv-python-headless==4.10.0.84 \
    pillow==10.4.0

WORKDIR /workspace
COPY assets/volumes/ /workspace/volumes/
COPY assets/queries/ /workspace/queries/

CMD ["sleep", "infinity"]
