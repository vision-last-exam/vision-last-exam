# VLE solver environment. solution/ and tests/ are never part of this build context.
FROM python:3.11-slim

ENV OMP_NUM_THREADS=1 \
    OPENBLAS_NUM_THREADS=1 \
    MKL_NUM_THREADS=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
    numpy==2.2.6 \
    scipy==1.15.2 \
    pillow==11.1.0 \
    opencv-python-headless==4.13.0.92

WORKDIR /workspace
COPY assets/clips /workspace/clips
COPY assets/roadway_calibration.json /workspace/roadway_calibration.json

CMD ["sleep", "infinity"]
