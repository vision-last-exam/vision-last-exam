FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
    numpy==1.26.4 \
    pillow==10.4.0 \
    opencv-python-headless==4.10.0.84 \
    scipy==1.13.1

WORKDIR /workspace
COPY assets/ /workspace/

CMD ["sleep", "infinity"]
