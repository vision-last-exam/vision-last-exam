# VLE solver environment. solution/ and tests/ are never part of this build context.
FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
    numpy \
    pillow \
    opencv-python-headless

WORKDIR /workspace
COPY assets/specimens /workspace/specimens
COPY assets/queries /workspace/queries
COPY assets/manifest.json /workspace/manifest.json

CMD ["sleep", "infinity"]
