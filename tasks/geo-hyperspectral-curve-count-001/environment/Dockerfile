# VLE solver environment. solution/ and tests/ are never part of this build context.
FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir numpy
WORKDIR /workspace
COPY assets/ /workspace/
CMD ["sleep", "infinity"]
