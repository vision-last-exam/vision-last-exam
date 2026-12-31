FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    libglib2.0-0 \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
    numpy \
    scipy \
    pillow \
    opencv-python-headless \
    scikit-image

WORKDIR /workspace
COPY assets/ /workspace/
RUN touch -t 202501010000 /workspace/obs_*.png

CMD ["sleep", "infinity"]
