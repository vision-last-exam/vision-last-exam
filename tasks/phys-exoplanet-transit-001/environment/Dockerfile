FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    OPENBLAS_NUM_THREADS=1 \
    OMP_NUM_THREADS=1

RUN pip install --no-cache-dir numpy==2.2.6 scipy==1.15.3 opencv-python-headless==4.12.0.88 pillow

WORKDIR /workspace
COPY assets /workspace/assets
